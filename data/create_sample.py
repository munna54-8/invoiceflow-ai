
from reportlab.pdfgen import canvas

pdf = canvas.Canvas("data/invoices/sample_invoice.pdf")

pdf.drawString(50, 800, "TAX INVOICE")
pdf.drawString(50, 760, "Invoice Number: INV-1001")
pdf.drawString(50, 730, "Supplier: ABC Technologies")
pdf.drawString(50, 700, "Invoice Date: 14-12-2026")
pdf.drawString(50, 670, "Description: Laptop")
pdf.drawString(50, 640, "Quantity: 2")
pdf.drawString(50, 610, "Unit Price: AED 2500")
pdf.drawString(50, 580, "VAT: AED 250")
pdf.drawString(50, 550, "Total: AED 5250")

pdf.save()

print("Sample invoice created.")
