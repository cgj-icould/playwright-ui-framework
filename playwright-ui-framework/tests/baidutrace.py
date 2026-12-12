# 安装: pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp-proto-grpc
import time
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource

# 1. 初始化 TracerProvider，定义服务名为 "baidu-auth-service"[reference:2]
resource = Resource.create({"service.name": "baidu-auth-service"})
provider = TracerProvider(resource=resource)
# 将数据发送到本地 Jaeger/Collector (假设运行在 4317 端口)
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint="http://localhost:4317", insecure=True)))
trace.set_tracer_provider(provider)

tracer = trace.get_tracer(__name__)

def simulate_login(username: str, password: str):
    # 2. 创建一个名为 "auth.login" 的根 Span，代表登录操作[reference:3]
    with tracer.start_as_current_span("auth.login") as span:
        span.set_attribute("auth.method", "password")
        span.set_attribute("user.id", username)
        
        try:
            # 模拟步骤 1：查询数据库校验用户 (创建子 Span)
            with tracer.start_as_current_span("db.query_user"):
                time.sleep(0.05) # 模拟数据库延迟
                span.set_attribute("db.system", "mysql")
                span.set_attribute("db.statement", "SELECT * FROM users WHERE username = ?")
                # 假设用户存在
                user_valid = True
            
            if not user_valid:
                raise ValueError("User not found")
            
            # 模拟步骤 2：验证密码 (创建子 Span)
            with tracer.start_as_current_span("auth.verify_password"):
                time.sleep(0.02) # 模拟哈希比对耗时
                span.set_attribute("auth.password.verified", True)
            
            # 模拟步骤 3：写入 Session 到 Redis (创建子 Span)
            with tracer.start_as_current_span("cache.set_session"):
                time.sleep(0.01) # 模拟 Redis 延迟
                span.set_attribute("cache.system", "redis")
                span.set_attribute("cache.key", f"session:{username}")
            
            span.set_attribute("auth.login.success", True) #[reference:4]
            span.set_attribute("operation.result", "success") #[reference:5]
            return {"status": "success", "token": "mock_jwt_token..."}
            
        except Exception as e:
            span.set_status(trace.StatusCode.ERROR, str(e)) # 标记 Span 为错误
            span.set_attribute("auth.login.success", False)
            span.set_attribute("auth.login.failure_reason", str(e)) #[reference:6]
            raise

# 模拟调用
simulate_login("baidu_user", "secure_password")
provider.shutdown()