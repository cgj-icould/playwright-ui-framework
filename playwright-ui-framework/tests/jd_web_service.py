import time
from fastapi import FastAPI
from pydantic import BaseModel
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.trace import format_trace_id
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

# Metrics 相关依赖 (OTel 原生)
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.exporter.prometheus import PrometheusMetricReader

# 【核心修改】：引入原生的 prometheus_client 用于手动注入 Exemplar
from prometheus_client import Histogram, make_asgi_app

# 1. 基础 OTel 资源定义
resource = Resource.create({"service.name": "jd-payment-service"})

# ================= 2. 追踪配置 (Traces) =================
trace_provider = TracerProvider(resource=resource)
trace_provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint="http://localhost:4317", insecure=True))
)
trace.set_tracer_provider(trace_provider)
tracer = trace.get_tracer(__name__)

# ================= 3. 指标配置 (Metrics) =================
reader = PrometheusMetricReader()
# 注意：因为 OTel 的 Histogram 有 Bug，我们把 exemplar_filter 去掉了，保留原生读取器即可
metric_provider = MeterProvider(resource=resource, metric_readers=[reader])
metrics.set_meter_provider(metric_provider)
meter = metrics.get_meter(__name__)

# 保留 OTel 的计数器（用于统计订单总量）
order_counter = meter.create_counter(
    name="jd_order_total",
    description="Total number of orders",
    unit="1"
)

# 【核心修改】：使用原生库定义直方图，替代 OTel 的 create_histogram
manual_duration = Histogram(
    'jd_manual_order_duration_seconds', 
    'Duration of order processing (Manual Injection)', 
    ['order_type']
)

# ================= 4. FastAPI 初始化与挂载 =================
app = FastAPI(title="JD Full Observability API")
FastAPIInstrumentor.instrument_app(app)

# 挂载 Prometheus 抓取接口
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# ================= 5. 业务接口 =================
class OrderRequest(BaseModel):
    order_id: str
    amount_cents: int

@app.post("/api/v1/orders")
async def create_order(req: OrderRequest):
    start_time = time.time()
    
    current_span = trace.get_current_span()
    # 获取当前上下文的 TraceID 字符串
    trace_id_hex = format_trace_id(current_span.get_span_context().trace_id)
    current_span.set_attribute("order.id", req.order_id)
    
    # 模拟业务耗时
    time.sleep(0.05)
    
    # 1. 使用 OTel 记录 Counter
    order_counter.add(1, {"order_type": "normal", "status": "success"})
    
    # 2. 【核心修改】：手动记录耗时，并强行把 trace_id 塞进 Exemplar 里
    manual_duration.labels(order_type="normal").observe(
        time.time() - start_time,
        exemplar={'trace_id': trace_id_hex} 
    )
    
    return {"status": "success", "order_id": req.order_id}