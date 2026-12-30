#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = main.read_text(encoding="utf-8")

# Reuse the already-tested diagnostic instrumentation, then remove diagnostic UI
# while retaining the exact successful invoice-save path.
a = s.index('String saveStage="validation";try{')
s = s[:a] + s[a:].replace('String saveStage="validation";try{', '', 1)
catch_block = '}catch(Exception ex){android.util.Log.e("NosaInvoiceSave","Invoice save failed at stage: "+saveStage,ex);new AlertDialog.Builder(MainActivity.this).setTitle("خطا در ثبت فاکتور").setMessage("مرحله: "+saveStage+"\\nنوع خطا: "+ex.getClass().getSimpleName()+"\\nشرح: "+(ex.getMessage()==null?"بدون شرح":ex.getMessage())+"\\n\\nجزئیات فنی در گزارش خطای برنامه ثبت شد.").setPositiveButton("باشه",null).show();'
if s.count(catch_block) != 1:
    raise SystemExit("Expected diagnostic invoice catch block not found exactly.")
s = s.replace(catch_block, '', 1)
# Removing the catch also removes its closing brace; retain only the click-listener brace.
old_tail = 'showPage("فروش");}}));dlg.show();'
if s.count(old_tail) != 1:
    raise SystemExit("Invoice listener tail did not match exactly once.")
s = s.replace(old_tail, 'showPage("فروش");}));dlg.show();', 1)
s = re.sub(r'saveStage=""[^"]*";', '', s)

# Keep the corrected cursor-safe amount formatter, without diagnostic dialogs.
helper_start = s.find('    private static boolean discountDiagnosticShown = false;')
helper_end = s.find('    private void addMoneyFormatter(EditText edit) {', helper_start)
if helper_start < 0 or helper_end < 0:
    raise SystemExit("Discount diagnostic helper boundaries not found.")
s = s[:helper_start] + s[helper_end:]
# Replace the formatter's diagnostic catch with production logging using brace matching.
fmt = s.index('    private void addMoneyFormatter(EditText edit) {')
catch_start = s.index('catch (Throwable ex) {', fmt)
brace = s.index('{', catch_start)
depth = 0
catch_end = None
for i in range(brace, len(s)):
    if s[i] == '{':
        depth += 1
    elif s[i] == '}':
        depth -= 1
        if depth == 0:
            catch_end = i + 1
            break
if catch_end is None:
    raise SystemExit("Could not locate formatter catch block.")
s = s[:catch_start] + 'catch (Throwable ex) { android.util.Log.e("NosaDiscount", "Amount formatting failed", ex); }' + s[catch_end:]
# Any remaining diagnostic callback becomes non-interactive production logging.
s = re.sub(r'showDiscountDiagnostic\\(ex,\\s*"[^"]*"\\)', 'android.util.Log.e("NosaDiscount", "Discount formatting/calculation failed", ex)', s)

for token in ("cursorAfterAmountDigits", "Invoice inserted successfully"):
    if token not in s:
        raise SystemExit("Stable source missing required tested code: " + token)
if "showDiscountDiagnostic" in s or "خطای تشخیصی مبلغ تخفیف" in s or "saveStage=" in s:
    raise SystemExit("Diagnostic discount UI remains in stable source.")
if 'setTitle("خطا در ثبت فاکتور")' in s:
    raise SystemExit("Diagnostic invoice-save UI remains in stable source.")

main.write_text(s, encoding="utf-8")
print("Prepared stable v0.3.15 source: tested invoice-save and cursor-safe discount fixes retained; diagnostic UI removed.")
