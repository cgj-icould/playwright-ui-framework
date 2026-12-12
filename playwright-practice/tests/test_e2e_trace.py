# test_e2e_trace.py
from playwright.sync_api import sync_playwright, expect

def test_shopping_with_trace():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        print("模拟用户点击下单...")
        # 直接发请求并接住响应结果
        response = page.request.post(
            "http://127.0.0.1:8000/api/v1/orders",
            data={"order_id": "JD_PW_TEST_2", "amount_cents": 88800}
        )

        # 1. 断言接口成功
        expect(response).to_be_ok()
        
        # 2. 打印所有的响应头，看看里面到底有没有（方便排错）
        print("\n--- 后端返回的响应头 ---")
        print(response.headers)
        print("------------------------\n")

        # 3. 直接从响应头里取值（Playwright 自动转小写）
        captured_trace_id = response.headers.get("x-trace-id")
        
        # 4. 断言抓取成功
        assert captured_trace_id is not None, "❌ 没有抓到 TraceID！请检查后端是否重启。"
        
        print(f"✅ 成功截获后端 TraceID: {captured_trace_id}")
        print(f"🔗 Jaeger 查案链接: http://localhost:16686/trace/{captured_trace_id}")

        browser.close()

if __name__ == "__main__":
    test_shopping_with_trace()