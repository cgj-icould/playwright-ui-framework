Write-Host "正在建立本地到 K8s 的网络通道..." -ForegroundColor Cyan

# 启动三个后台进程，分别转发 Collector、Jaeger 和 Grafana 的端口
Start-Process powershell -ArgumentList "-NoExit", "-Command", "kubectl port-forward svc/my-collector-collector 4318:4318"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "kubectl port-forward svc/jaeger-ui 16686:16686"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "kubectl port-forward svc/grafana 3000:3000"

Write-Host "三个通道已全部建立！" -ForegroundColor Green