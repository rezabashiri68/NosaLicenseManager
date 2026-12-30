from pathlib import Path
import sys

p = Path(sys.argv[1]) / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = p.read_text(encoding="utf-8")

anchor = "    private void addMoneyFormatter(EditText edit) {"
if s.count(anchor) != 1:
    raise SystemExit("Money formatter anchor not unique; source unchanged.")

diagnostic = """    private static boolean discountDiagnosticShown = false;

    private void showDiscountDiagnostic(Throwable error, String stage) {
        android.util.Log.e("NosaDiscountTyping", "Failure at " + stage, error);
        if (discountDiagnosticShown || isFinishing()) return;
        discountDiagnosticShown = true;
        java.io.StringWriter sw = new java.io.StringWriter();
        java.io.PrintWriter pw = new java.io.PrintWriter(sw);
        error.printStackTrace(pw);
        pw.flush();
        String details = "مرحله: " + stage + "\\nنوع خطا: " + error.getClass().getName()
                + "\\nشرح: " + (error.getMessage() == null ? "بدون شرح" : error.getMessage())
                + "\\n\\nجزئیات فنی:\\n" + sw.toString();
        android.widget.TextView detailView = new android.widget.TextView(this);
        detailView.setText(details);
        detailView.setTextIsSelectable(true);
        int pad = (int) (16 * getResources().getDisplayMetrics().density);
        detailView.setPadding(pad, pad, pad, pad);
        new AlertDialog.Builder(this)
                .setTitle("خطای تشخیصی مبلغ تخفیف")
                .setMessage(details)
                .setPositiveButton("باشه", null)
                .show();
    }

"""
s = s.replace(anchor, diagnostic + anchor, 1)

start = s.index(anchor)
end = s.index("    private String jalaliToday()", start)
part = s[start:end]
formatter_start = part.index(anchor)
formatter_end = part.index("    }", part.index("        });", formatter_start)) + 6
safe_formatter = """    private void addMoneyFormatter(EditText edit) {
        edit.addTextChangedListener(new TextWatcher() {
            private boolean changing;
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            public void onTextChanged(CharSequence s, int start, int before, int count) {}
            public void afterTextChanged(Editable e) {
                if (changing) return;
                changing = true;
                try {
                    String raw = e.toString();
                    int selection = edit.getSelectionStart();
                    int cursor = selection < 0 ? raw.length() : Math.max(0, Math.min(selection, raw.length()));
                    int digitsBeforeCursor = countAmountDigits(raw.subSequence(0, cursor));
                    long amount = parseAmount(raw);
                    String formatted = amount == 0 ? "" : formatAmount(amount);
                    if (!formatted.equals(raw)) {
                        e.replace(0, e.length(), formatted);
                        final int target = cursorAfterAmountDigits(formatted, digitsBeforeCursor);
                        edit.post(() -> {
                            try {
                                if (!edit.hasFocus()) return;
                                int currentLength = edit.getText() == null ? 0 : edit.getText().length();
                                int safePosition = Math.max(0, Math.min(target, currentLength));
                                edit.setSelection(safePosition);
                            } catch (Throwable selectionError) {
                                showDiscountDiagnostic(selectionError, "تنظیم مکان‌نما پس از قالب‌بندی");
                            }
                        });
                    }
                } catch (Throwable ex) {
                    showDiscountDiagnostic(ex, "قالب‌بندی سه‌رقمی هنگام تایپ");
                } finally {
                    changing = false;
                }
            }
        });
    }

"""
part = part[:formatter_start] + safe_formatter + part[formatter_end:]
s = s[:start] + part + s[end:]
old = """                } finally {
                    changing = false;
                }"""
new = """                } catch (Throwable ex) {
                    showDiscountDiagnostic(ex, "قالب‌بندی سه‌رقمی هنگام تایپ");
                } finally {
                    changing = false;
                }"""
if part.count(old) != 1:
    raise SystemExit("Formatter catch insertion point not found exactly; source unchanged.")
part = part.replace(old, new, 1)
s = s[:start] + part + s[end:]

old_calc = 'Runnable calculate=()->{long total=0;for(int i=0;i<moduleChecks.size();i++)if(moduleChecks.get(i).isChecked())total+=modulePrices[i];long d=parseAmount(discount.getText().toString()),off=discountType[0]==1?Math.round(total*Math.min(100,d)/100.0):discountType[0]==2?Math.min(total,d):0;totalText.setText("مبلغ نهایی: "+formatAmount(Math.max(0,total-off))+" تومان");};'
new_calc = 'Runnable calculate=()->{try{long total=0;for(int i=0;i<moduleChecks.size();i++)if(moduleChecks.get(i).isChecked())total+=modulePrices[i];long d=parseAmount(discount.getText().toString()),off=discountType[0]==1?Math.round(total*Math.min(100,d)/100.0):discountType[0]==2?Math.min(total,d):0;totalText.setText("مبلغ نهایی: "+formatAmount(Math.max(0,total-off))+" تومان");}catch(Throwable ex){showDiscountDiagnostic(ex,"محاسبه مبلغ نهایی فاکتور");}};'
if s.count(old_calc) != 1:
    raise SystemExit("Invoice calculation lambda not found exactly; source unchanged.")
s = s.replace(old_calc, new_calc, 1)

p.write_text(s, encoding="utf-8")
print("Added guarded discount formatter and calculation diagnostics:", p)
