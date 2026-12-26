from pathlib import Path
p=Path("app/src/main/java/com/nosa/licensemanager/MainActivity.java")
s=p.read_text(encoding="utf-8")

# Fix the customer summary method signature used by the v0.3.8 patch.
a="private void showCustomerLicenseSummary(long customerDbId,EditText customerNameField){"
b="private void showCustomerLicenseSummary(long customerDbId,String customerName){"
if a in s:
    s=s.replace(a,b,1)
a='setTitle("وضعیت مجوز — "+customerNameField.getText().toString())'
b='setTitle("وضعیت مجوز — "+customerName)'
if a in s:
    s=s.replace(a,b,1)

# Expose the already-implemented existing-license import flow in the Licenses page.
needle='            action("۲. واردکردن فایل درخواست دستگاه (.ncar)","⇧",()->pickActivationRequest());'
replacement='            action("افزودن دستگاه به مجوز موجود","＋",()->pickExistingLicense());\n'+needle
if 'action("افزودن دستگاه به مجوز موجود"' not in s:
    if needle not in s:
        raise SystemExit("Could not locate the license-page activation-request action")
    s=s.replace(needle,replacement,1)

p.write_text(s,encoding="utf-8")
print("Customer summary compatibility checked; existing-license device-add action is now visible.")
