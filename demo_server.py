"""demo_server.py - creates 3 FICTIONAL training pages and serves them on your laptop only.

Run in one terminal and leave it running:   python demo_server.py
Then in a second terminal:
  python web_check.py --url http://localhost:8000/invest.html http://localhost:8000/bank.html http://localhost:8000/shop.html

Pages use made-up brands, send no data anywhere, and are reachable only from this computer.
"""
import os
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler

BANNER = ('<div style="background:#fff3cd;padding:6px;font:12px sans-serif;border-bottom:1px solid #999">'
          'TRAINING DEMO PAGE - fictional, for cyber patrol tool testing only</div>')

PAGES = {
    "invest.html": """<html><head><title>MegaProfit Invest - Double Your Money</title></head><body>
<h1>MegaProfit Invest</h1><h2>Earn 300% returns in 7 days - guaranteed!</h2>
<p>100% safe and legal. Limited slots, pay now to secure your place.</p>
<p>Pay registration fee by UPI: <b>megaprofit.pay@okdemo</b> or scan QR to pay.</p>
<p>Or bank transfer to personal account 000111222333, IFSC DEMO0001234. USDT also accepted.</p>
<form><input placeholder="Name"><input placeholder="Mobile"><button>Register now</button></form>
<p>Join our Telegram: @megaprofit_vip</p></body></html>""",
    "bank.html": """<html><head><title>Demo Bank NetBanking - Verify KYC</title></head><body>
<h1>Demo Bank - Urgent KYC Update</h1>
<p>Your account will be blocked today. Login now to update PAN and avoid suspension.</p>
<form><input placeholder="Customer ID"><input type="password" placeholder="Password">
<input placeholder="Card number"><input placeholder="OTP"><button>Login</button></form>
</body></html>""",
    "shop.html": """<html><head><title>Super Deals Store - 90% OFF Phones</title></head><body>
<h1>Super Deals Store</h1><h2>Brand new phone only Rs 999 - flash sale ends in 10 minutes!</h2>
<p>Payment options: UPI superdeals.shop@okdemo, gift card, bank transfer to 444555666777 (IFSC DEMO0005678).</p>
<p>No refund. Contact on WhatsApp only. Pay now and we will ship.</p></body></html>""",
}


def make_pages():
    os.makedirs("demo_pages", exist_ok=True)
    for name, html in PAGES.items():
        with open(os.path.join("demo_pages", name), "w", encoding="utf-8") as f:
            f.write(html.replace("<body>", "<body>" + BANNER, 1))


if __name__ == "__main__":
    make_pages()
    handler = partial(SimpleHTTPRequestHandler, directory="demo_pages")
    # 127.0.0.1 = only this computer can reach it
    print("Serving demo pages at http://localhost:8000/  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", 8000), handler).serve_forever()
