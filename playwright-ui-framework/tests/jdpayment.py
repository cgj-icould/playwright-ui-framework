# 安装: pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp-proto-grpc
import time
import threading
from opentelemetry import trace, context as otel_context
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.trace import StatusCode, format_trace_id

# 1. 服务名改成京东支付服务
resource = Resource.create({"service.name": "jd-payment-service"})
provider = TracerProvider(resource=resource)
provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint="http://localhost:4317", insecure=True))
)
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)


# ==================== 链路 1：用户下单 + 支付 ====================
def create_order_and_pay(order_id: str, sku: str, qty: int,
                         amount_cents: int, pay_channel: str):
    """
    京东下单支付主链路：
    Gateway -> Product -> Inventory(preempt) -> Order(persist) -> Payment -> ThirdParty
    """
    with tracer.start_as_current_span("order.create") as order_span:
        order_span.set_attribute("order.id", order_id)
        order_span.set_attribute("order.amount.cents", amount_cents)
        order_span.set_attribute("order.type", "normal")
        order_span.set_attribute("channel", "jd-app")
        order_span.set_attribute("sku", sku)
        order_span.set_attribute("qty", qty)

        # 京东全链路透传的就是这个 trace_id（OpenTelemetry 内部 32 位 hex，与 B3 TraceId 同格式）
        trace_id = format_trace_id(order_span.get_span_context().trace_id)
        print(f"[下单] trace_id = {trace_id}")

        try:
            # 步骤1：商品服务 - 查 SKU
            with tracer.start_as_current_span("product.query_sku") as product_span:
                product_span.set_attribute("product.sku", sku)
                product_span.set_attribute("db.system", "mysql")
                product_span.set_attribute("db.statement", "SELECT * FROM product WHERE sku = ?")
                time.sleep(0.03)
                product_span.set_attribute("product.price.cents", amount_cents // qty)

            # 步骤2：库存服务 - 预占库存
            with tracer.start_as_current_span("inventory.preempt") as inv_span:
                inv_span.set_attribute("inventory.sku", sku)
                inv_span.set_attribute("inventory.qty", qty)
                inv_span.set_attribute("inventory.mode", "preempt")
                time.sleep(0.05)
                inv_span.set_attribute("inventory.preempt.success", True)

            # 步骤3：订单服务 - 订单落库
            with tracer.start_as_current_span("order.persist") as persist_span:
                persist_span.set_attribute("db.system", "mysql")
                persist_span.set_attribute("db.statement", "INSERT INTO orders (id, sku, amount_cents, status) VALUES (?,?,?,?)")
                time.sleep(0.02)
                persist_span.set_attribute("order.status", "WAIT_PAY")

            # 步骤4：支付服务 - 发起支付
            with tracer.start_as_current_span("payment.initiate") as pay_span:
                pay_span.set_attribute("pay.channel", pay_channel)
                pay_span.set_attribute("order.id", order_id)

                # 步骤4.1：调第三方支付网关（支付耗时飙升 80% 出在这段，必须单独 Span）
                with tracer.start_as_current_span("payment.third-party.charge") as tp_span:
                    tp_span.set_attribute("http.method", "POST")
                    tp_span.set_attribute("http.url", f"https://pay.jd.com/{pay_channel}/charge")
                    time.sleep(0.08)          # 模拟第三方延迟
                    tp_span.set_attribute("third-party.result", "SUCCESS")

                pay_span.set_attribute("pay.status", "SUCCESS")

            order_span.set_attribute("order.pay.success", True)
            order_span.set_attribute("operation.result", "success")
            return {"status": "success", "order_id": order_id, "trace_id": trace_id}

        except Exception as e:
            order_span.set_status(StatusCode.ERROR, str(e))
            order_span.set_attribute("order.pay.success", False)
            order_span.set_attribute("order.failure_reason", str(e))
            raise


# ==================== 链路 2：支付回调（独立入口，最容易断链） ====================
def handle_pay_callback(order_id: str, amount_cents: int, pay_channel: str):
    """
    第三方支付回调：这是独立入口的链路。
    生产上如果不处理 context，它和上面的下单链路会完全断开。
    """
    with tracer.start_as_current_span("pay.callback.receive") as callback_span:
        callback_span.set_attribute("callback.source", "third-party")
        callback_span.set_attribute("order.id", order_id)
        callback_span.set_attribute("pay.channel", pay_channel)
        callback_span.set_attribute("order.amount.cents", amount_cents)

        # 1. 验签（支付回调故障高发点，单独 Span）
        with tracer.start_as_current_span("pay.callback.verify") as verify_span:
            time.sleep(0.005)
            verify_span.set_attribute("verify.result", True)

        # 2. 更新订单状态
        with tracer.start_as_current_span("order.update_status") as status_span:
            status_span.set_attribute("db.system", "mysql")
            status_span.set_attribute("db.statement", "UPDATE orders SET status='PAID' WHERE id=?")
            time.sleep(0.02)
            status_span.set_attribute("order.status", "PAID")

        # 3. 异步后续动作：把当前 context 显式带进子线程，否则异步那段是孤儿链路
        ctx = otel_context.get_current()
        _async_post_pay(ctx, order_id)

        callback_span.set_attribute("callback.result", "success")
        return "success"


def _async_post_pay(ctx, order_id: str):
    """异步线程处理回调后续（发 MQ / 加积分 / 发通知），显式 attach context 续链。"""
    def run():
        token = otel_context.attach(ctx)        # Python 没有 MDC，用 context attach 续链
        try:
            with tracer.start_as_current_span("post_pay.async_notify") as span:
                span.set_attribute("order.id", order_id)
                span.set_attribute("notify.channel", "mq")
                time.sleep(0.01)
                span.set_attribute("notify.result", "sent")
        finally:
            otel_context.detach(token)

    t = threading.Thread(target=run, name="post-pay-async")
    t.start()
    t.join()


# ==================== 模拟调用 ====================
if __name__ == "__main__":
    # 一笔 299 元的京东订单
    create_order_and_pay(
        order_id="JD202412070001",
        sku="SKU10086",
        qty=1,
        amount_cents=29900,
        pay_channel="jdpay",
    )

    # 支付成功后，第三方回调（独立入口链路）
    handle_pay_callback(
        order_id="JD202412070001",
        amount_cents=29900,
        pay_channel="jdpay",
    )

    provider.shutdown()