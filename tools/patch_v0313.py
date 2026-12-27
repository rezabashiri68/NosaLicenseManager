# Diagnostic helper for the v0.3.13 source review.
#!/usr/bin/env python3
from pathlib import Path
import re,sys
root=Path(sys.argv[1])
p=root/"app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s=p.read_text(encoding="utf-8")
for term in ("sellerInfoForm","modulePricing","priceModules","invoicePreview","previewInvoice","printInvoice","showInvoice","PrintDocumentAdapter","PdfDocument","createPrintDocumentAdapter","WebView"):
    hits=[m.start() for m in re.finditer(re.escape(term),s)]
    if hits:
        print("\\n===== TERM "+term+" ("+str(len(hits))+") =====")
        for pos in hits[:12]:
            start=max(0,s.rfind("\\n",0,max(0,pos-800)))
            end=min(len(s),pos+1800)
            print(s[start:end])
print("\\n===== METHOD SIGNATURES =====")
for line in s.splitlines():
    if re.match(r"\\s*(private|public|protected)\\s+.*\\(",line):
        print(line[:300])

# Trigger source-inspection build after workflow filter correction.
