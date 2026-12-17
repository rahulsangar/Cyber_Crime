import pandas as pd

rows = [
    ("NCRP0001", "Online Investment Fraud", "I invested Rs 50000 on website https://quick-profit-invest.example after a Telegram group @fastprofit_india added me. Paid to UPI ID profit.manager88@okaxis. They promised 3x returns in 7 days."),
    ("NCRP0002", "Online Job Fraud", "Got a WhatsApp message from +91 9876501234 offering a work from home task job. Told to pay registration fee to UPI ID taskhire.pay@ybl on www.taskearn-jobs.example. Contact email hr.taskearn@gmail.com"),
    ("NCRP0003", "Online Shopping Fraud", "Ordered shoes from instagram page instagram.com/trendy_kicks_store. Website link http://trendykicks-sale.example asked payment to bank account 123456789012 IFSC SBIN0001234. Product never came."),
    ("NCRP0004", "Customer Care Fraud", "Searched bank customer care on Google and called 18001234567 fake number. They sent link http://bank-kyc-update.example/login and asked for card details. Telegram handle @kyc_support_desk"),
    ("NCRP0005", "Online Investment Fraud", "Facebook ad led me to https://www.crypto-doubler.example . They asked me to send USDT to wallet TXyz1234abcd5678efgh9012ijkl3456mn. Support on WhatsApp https://wa.me/919812345678"),
    ("NCRP0006", "Loan App Fraud", "Installed loan app from link http://instant-loan-now.example/app.apk. After loan they threatened me and called from +91 9123456780. Money taken by UPI loanrecovery@paytm"),
    ("NCRP0007", "Online Job Fraud", "Telegram channel t.me/part_time_jobs_2026 asked to like YouTube videos for money. Admin @task_admin_pro asked deposit in UPI ID taskadmin99@oksbi. Website www.youtubetask-earn.example"),
    ("NCRP0008", "Online Shopping Fraud", "Bought phone from website https://mobile-mega-deals.example which looked like a famous store. Paid by UPI profit.manager88@okaxis. Seller email megadeals.help@gmail.com"),
    ("NCRP0009", "Phishing", "Received SMS with link http://sbi-netbanking-verify.example to update PAN. I entered my net banking id and lost money. Sender number +91 9000011122"),
    ("NCRP0010", "Online Investment Fraud", "Instagram account instagram.com/stock_guru_ravi told me to join WhatsApp group and invest at https://quick-profit-invest.example. Paid Rs 20000 to UPI ID profit.manager88@okaxis"),
    ("NCRP0011", "Sextortion", "Someone from Facebook profile facebook.com/priya.sharma.4455 video called me and threatened to share video. Asked Rs 10000 on UPI priya.pay@ybl. Phone +91 9345678901"),
    ("NCRP0012", "Fake Government Website", "Applied for driving licence on www.parivahan-sarathi.example and paid Rs 1500 via QR code. No licence received. Contact mail info@parivahan-sarathi.example"),
    ("NCRP0013", "Online Job Fraud", "Offered data entry job on https://dataentry-hire.example, asked Rs 2000 security deposit to bank account 998877665544 IFSC HDFC0001111. WhatsApp +91 9876501234"),
    ("NCRP0014", "Gift Card Fraud", "Caller said I won a lottery and asked me to buy gift cards and share codes. Website https://lucky-winner-claim.example. Telegram @lucky_claim_help"),
    ("NCRP0015", "Online Investment Fraud", "Joined Telegram group t.me/fastprofit_india and downloaded trading app from https://trade-pro-global.example. Deposited through UPI ID globaltrade.pay@okicici. Could not withdraw."),
    ("NCRP0016", "Online Shopping Fraud", "Ordered saree from www.silk-saree-outlet.example through Instagram ad. Payment asked via UPI ID silk.outlet@ybl. Phone +91 9988776655. Never delivered."),
    ("NCRP0017", "Customer Care Fraud", "Fake courier customer care number 18009998877 sent link http://courier-redelivery.example/pay to pay Rs 25. Money debited by UPI. Telegram @courier_help_desk"),
    ("NCRP0018", "Online Investment Fraud", "WhatsApp message from +91 9812345678 about IPO scheme. Told to open https://ipo-allotment-vip.example and pay to bank account 556677889900 IFSC ICIC0002222"),
    ("NCRP0019", "Phishing", "Email from support@amaz0n-refund.example said refund pending, link http://amaz0n-refund.example/claim. I shared card number. Money lost."),
    ("NCRP0020", "Online Job Fraud", "Hotel review task job on Telegram @hotel_review_jobs. Website https://hotelrating-earn.example. Paid to UPI ID hotel.earn@okaxis. They kept asking more money."),
]

df = pd.DataFrame(rows, columns=["Complaint ID", "Crime Category", "Crime Additional Information"])
df.to_excel("complaints.xlsx", index=False)
print(len(df), "rows written")
