import time
from fastapi import FastAPI
from pydantic import BaseModel
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

# 【新增】导入 Metrics 和 Prometheus 相关的包
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from prometheus_client import make_asgi_app

# 1. 初始化 Traces（和之前一样，发给 Jaeger）
resource = Resource.create({"service.name": "jd-payment-service"})
trace_provider = TracerProvider(resource=resource)
trace_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint="http://localhost:4317", insecure=True)))
trace.set_tracer_provider(trace_provider)

# 2. 【新增】初始化 Metrics（暴露给 Prometheus）
# 启动 Prometheus 读取器
reader = PrometheusMetricReader()
metric_provider = MeterProvider(resource=resource, metric_readers=[reader])
metrics.set_meter_provider(metric_provider)
meter = metrics.get_meter(__name__)

# 3. 【新增】定义业务指标（创建一个计数器 Counter）
# 记录订单总数，带有两个标签：类型(vip/normal) 和 状态(success/fail)
order_counter = meter.create_counter(
    name="jd_order_total",
    description="Total number of orders",
    unit="1"
)

app = FastAPI(title="JD Metrics API")
FastAPIInstrumentor.instrument_app(app)

# 4. 【新增】挂载 Prometheus 专用的拉取端点
# Prometheus 会定期请求 http://127.0.0.1:8000/metrics 来拿数据
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

class OrderRequest(BaseModel):
    order_id: str
    amount_cents: int

@app.post("/api/v1/orders")
async def create_order(req: OrderRequest):
    # 业务逻辑：记录指标（带标签）
    order_counter.add(1, {"order_type": "normal", "status": "success"})
    return {"status": "success"}

@app.post("/api/v1/orders/vip")
async def create_vip_order(req: OrderRequest):
    # 业务逻辑：VIP 订单记录指标
    order_counter.add(1, {"order_type": "vip", "status": "success"})
    return {"status": "success", "msg": "VIP processed"}