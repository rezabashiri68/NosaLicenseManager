#!/usr/bin/env python3
from pathlib import Path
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

# Keep the corrected cursor-safe amount formatter, without diagnostic dialogs.
helper_start = s.find('    private static boolean discountDiagnosticShown = false;')
helper_end = s.find('    private void addMoneyFormatter(EditText edit) {', helper_start)
if helper_start < 0 or helper_end < 0:
    raise SystemExit("Discount diagnostic helper boundaries not found.")
s = s[:helper_start] + s[helper_end:]
s = s.replace('catch (Throwable ex) {\\n                    showDiscountDiagnostic(ex, "قالب‌بندی سه‌رقمی هنگام تایپ");\\n                }',
              'catch (Throwable ex) { android.util.Log.e("NosaDiscount", "Amount formatting failed", ex); }', 1)
s = s.replace('catch(Throwable ex){showDiscountDiagnostic(ex,"محاسبه مبلغ نهایی فاکتور");}',
              'catch(Throwable ex){android.util.Log.e("NosaDiscount","Invoice total calculation failed",ex);}', 1)

for token in ("cursorAfterAmountDigits", "Invoice inserted successfully", "database-write"):
    if token not in s:
        raise SystemExit("Stable source missing required tested code: " + token)
if "showDiscountDiagnostic" in s or "خطای تشخیصی مبلغ تخفیف" in s:
    raise SystemExit("Diagnostic discount UI remains in stable source.")
if 'setTitle("خطا در ثبت فاکتور")' in s:
    raise SystemExit("Diagnostic invoice-save UI remains in stable source.")

main.write_text(s, encoding="utf-8")
print("Prepared stable v0.3.15 source: tested invoice-save and cursor-safe discount fixes retained; diagnostic UI removed.")
