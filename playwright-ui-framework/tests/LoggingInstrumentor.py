import logging
from opentelemetry.instrumentation.logging import LoggingInstrumentor

# 启用日志埋点，但不修改默认格式
LoggingInstrumentor().instrument(set_logging_format=False) #[reference:12]

# 自定义格式，引用注入的 %(otelTraceID)s 和 %(otelSpanID)s
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [trace_id=%(otelTraceID)s span_id=%(otelSpanID)s] %(message)s'
)
logger = logging.getLogger(__name__)

# 在 Span 活跃的上下文中打印日志，Trace ID 会自动填充
with tracer.start_as_current_span("some.operation"):
    logger.info("这条日志会自动带上当前的 Trace ID")