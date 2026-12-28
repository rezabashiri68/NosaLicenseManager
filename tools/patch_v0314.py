#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/nosa/licensemanager/MainActivity.java"
s = main.read_text(encoding="utf-8")

# 1) Persist revocation state and a snapshot of the issued entitlement in history.
s = s.replace('super(MainActivity.this,"nosa_license_manager.db",null,6);',
              'super(MainActivity.this,"nosa_license_manager.db",null,7);', 1)
s = s.replace('issued_at TEXT)");',
              "issued_at TEXT,status TEXT NOT NULL DEFAULT 'active',revoked_at TEXT,license_data TEXT)\");", 1)
anchor = """if(o<6){d.execSQL("ALTER TABLE sales ADD COLUMN seller_snapshot TEXT DEFAULT '{}'");"""
if anchor not in s:
    raise SystemExit("DB v6 migration anchor not found")
# Add the v7 migration after the complete v6 migration block, immediately before count().
needle = '}}} String count(String table)'
replacement = '''}}if(o<7){d.execSQL("ALTER TABLE issuance_history ADD COLUMN status TEXT NOT NULL DEFAULT 'active'");d.execSQL("ALTER TABLE issuance_history ADD COLUMN revoked_at TEXT");d.execSQL("ALTER TABLE issuance_history ADD COLUMN license_data TEXT");}} String count(String table)'''
if s.count(needle) != 1:
    raise SystemExit("DB migration tail anchor mismatch")
s = s.replace(needle, replacement, 1)

# 2) Hide revoked profiles from the selectable active-license list.
old = '''                idsList.add(id);
                labelsList.add(o.optString("customer","مشتری")+" — "+o.optString("product","محصول"));'''
new = '''                Cursor revoked=db.getReadableDatabase().rawQuery("SELECT COUNT(*) FROM issuance_history WHERE license_id=? AND status='revoked'",new String[]{id});
                boolean isRevoked=revoked.moveToFirst()&&revoked.getInt(0)>0;revoked.close();
                if(isRevoked) continue;
                idsList.add(id);
                labelsList.add(o.optString("customer","مشتری")+" — "+o.optString("product","محصول"));'''
if s.count(old) != 1:
    raise SystemExit("License profile chooser anchor mismatch")
s = s.replace(old, new, 1)

# 3) Show history statuses and add a seller-side revoke action to the customer license summary.
old = '''        Cursor history=db.getReadableDatabase().rawQuery("SELECT product,device_count,issued_at FROM issuance_history WHERE customer_id=? ORDER BY id DESC LIMIT 10",new String[]{customerId});
        StringBuilder historyText=new StringBuilder(message).append("\\n\\nسوابق اخیر صدور:");
        if(!history.moveToFirst())historyText.append("\\nسابقه‌ای ثبت نشده است.");
        else do{
            historyText.append("\\n• ").append(history.getString(0)).append(" — ")
                .append(history.getInt(1)).append(" دستگاه — ")
                .append(displayJalaliDate(history.getString(2)));
        }while(history.moveToNext());
        history.close();
        new AlertDialog.Builder(this).setTitle("وضعیت مجوز — "+customerName)
            .setMessage(historyText.toString()).setPositiveButton("باشه",null).show();'''
new = '''        Cursor history=db.getReadableDatabase().rawQuery("SELECT product,device_count,issued_at,status,revoked_at FROM issuance_history WHERE customer_id=? ORDER BY id DESC LIMIT 20",new String[]{customerId});
        StringBuilder historyText=new StringBuilder(message).append("\\n\\nسوابق صدور:");
        if(!history.moveToFirst())historyText.append("\\nسابقه‌ای ثبت نشده است.");
        else do{
            String state="revoked".equals(history.getString(3))?"باطل‌شده":"فعال";
            historyText.append("\\n• ").append(history.getString(0)).append(" — ")
                .append(history.getInt(1)).append(" دستگاه — ")
                .append(displayJalaliDate(history.getString(2))).append(" — ").append(state);
            if("revoked".equals(history.getString(3))&&history.getString(4)!=null)
                historyText.append(" (ابطال: ").append(displayJalaliDate(history.getString(4))).append(")");
        }while(history.moveToNext());
        history.close();
        AlertDialog.Builder summary=new AlertDialog.Builder(this).setTitle("وضعیت مجوز — "+customerName)
            .setMessage(historyText.toString()).setPositiveButton("باشه",null);
        if(!raw.isEmpty()) summary.setNeutralButton("ابطال مجوز", (d,w)->confirmRevokeCustomerLicense(customerDbId,customerName));
        summary.show();'''
if s.count(old) != 1:
    raise SystemExit("Customer license history dialog anchor mismatch")
s = s.replace(old, new, 1)

# 4) Add revocation flow. This is intentionally seller-side only: no customer app or remote action.
anchor = '    private void recordIssuanceHistory(){'
method = '''    private void confirmRevokeCustomerLicense(long customerDbId,String customerName){
        String customerId="CUS-"+customerDbId;
        String raw=licensePrefs().getString(entitlementKey(customerId,"data"),"");
        if(raw.isEmpty()){toast("برای این مشتری مجوز فعالی ثبت نشده است.");return;}
        Cursor c=db.getReadableDatabase().rawQuery("SELECT license_id FROM issuance_history WHERE customer_id=? AND status='active' ORDER BY id DESC LIMIT 1",new String[]{customerId});
        String licenseId=c.moveToFirst()?c.getString(0):"";c.close();
        if(licenseId.isEmpty()){toast("شناسه مجوز فعال در سوابق پیدا نشد؛ اطلاعات حذف نشد.");return;}
        new AlertDialog.Builder(this).setTitle("ابطال مجوز")
            .setMessage("مجوز مشتری «"+customerName+"» در برنامه فروشنده باطل شود؟\\n\\nسوابق صدور حفظ می‌شوند و امکان صدور مجوز جایگزین وجود خواهد داشت. این عملیات فایل مجوزی را که قبلاً روی رایانه مشتری نصب شده از راه دور غیرفعال نمی‌کند.")
            .setNegativeButton("انصراف",null).setPositiveButton("تأیید ابطال",(d,w)->revokeCustomerLicense(customerId,licenseId,raw)).show();
    }
    private void revokeCustomerLicense(String customerId,String licenseId,String licenseData){
        SQLiteDatabase writable=db.getWritableDatabase();
        writable.beginTransaction();
        try{
            ContentValues values=new ContentValues();
            values.put("status","revoked");
            values.put("revoked_at",new SimpleDateFormat("yyyy-MM-dd HH:mm:ss",Locale.US).format(new Date()));
            values.put("license_data",licenseData);
            int changed=writable.update("issuance_history",values,"customer_id=? AND license_id=? AND status='active'",new String[]{customerId,licenseId});
            if(changed==0)throw new IllegalStateException("سابقه فعال این مجوز پیدا نشد؛ هیچ اطلاعاتی حذف نشد.");
            writable.setTransactionSuccessful();
        }finally{writable.endTransaction();}
        SharedPreferences.Editor edit=licensePrefs().edit().remove(entitlementKey(customerId,"data"));
        if(licenseId.equals(activeLicenseId)){
            activeLicenseId="";
            activationFingerprints.clear();
            pendingActivationRequest=null;
            edit.remove("active_license_id");
        }
        edit.apply();
        toast("مجوز در برنامه فروشنده باطل شد؛ سوابق حفظ شدند.");
        showCustomerLicenseSummary(Long.parseLong(customerId.substring(4)),licensePrefs().getString(profileKey(licenseId,"customer"),"مشتری"));
    }
'''
if s.count(anchor) != 1:
    raise SystemExit("Issuance history method anchor mismatch")
s = s.replace(anchor, method + anchor, 1)

# 5) Record new issues explicitly as active.
old = 'v.put("issued_at",new SimpleDateFormat("yyyy-MM-dd HH:mm:ss",Locale.US).format(new Date()));db.getWritableDatabase().insert("issuance_history",null,v);'
new = 'v.put("issued_at",new SimpleDateFormat("yyyy-MM-dd HH:mm:ss",Locale.US).format(new Date()));v.put("status","active");db.getWritableDatabase().insert("issuance_history",null,v);'
if s.count(old) != 1:
    raise SystemExit("Issuance history insert anchor mismatch")
s = s.replace(old, new, 1)

main.write_text(s, encoding="utf-8")

# 6) Version bump.
gradle = root / "app/build.gradle"
g = gradle.read_text(encoding="utf-8")
g = g.replace("versionCode 15", "versionCode 16").replace("versionName '0.3.13'", "versionName '0.3.14'")
if "versionCode 16" not in g or "versionName '0.3.14'" not in g:
    raise SystemExit("Version 0.3.14 update failed")
gradle.write_text(g, encoding="utf-8")

check = main.read_text(encoding="utf-8")
for token in ("confirmRevokeCustomerLicense", "revokeCustomerLicense", "status TEXT NOT NULL DEFAULT 'active'", "license_data TEXT", "setNeutralButton("):
    if token not in check:
        raise SystemExit("Missing revocation guard: " + token)
print("Applied v0.3.14 seller-side license revocation with preserved history and replacement issuance path.")

# 7) Expose a direct, discoverable entry point on the Licenses page.
# The selected-license card is not the issuance-history screen; let the seller
# open customer history directly without first navigating the issuance flow.
anchor = 'action("انتخاب / تغییر مجوز فعال"'
pos = s.find(anchor)
if pos < 0:
    raise SystemExit("Active-license selector action anchor not found")
line_end = s.find(";", pos)
if line_end < 0:
    raise SystemExit("Active-license selector action statement end not found")
visible_action = '\n        action("سوابق و ابطال مجوزها", "⊘", () -> showRevocationCustomerPicker());'
if "showRevocationCustomerPicker()" not in s:
    s = s[:line_end+1] + visible_action + s[line_end+1:]

picker_anchor = '    private void confirmRevokeCustomerLicense(long customerDbId,String customerName){'
picker_method = '''    private void showRevocationCustomerPicker(){
        Cursor c=db.getReadableDatabase().rawQuery(
            "SELECT id,name FROM customers WHERE EXISTS (SELECT 1 FROM issuance_history h WHERE h.customer_id='CUS-'||customers.id) ORDER BY name COLLATE NOCASE",null);
        if(!c.moveToFirst()){
            c.close();
            new AlertDialog.Builder(this).setTitle("سوابق و ابطال مجوزها")
                .setMessage("هنوز سابقه صدور مجوزی برای مشتریان ثبت نشده است.")
                .setPositiveButton("باشه",null).show();
            return;
        }
        java.util.ArrayList<Long> ids=new java.util.ArrayList<>();
        java.util.ArrayList<String> labels=new java.util.ArrayList<>();
        do{ids.add(c.getLong(0));labels.add(c.getString(1));}while(c.moveToNext());
        c.close();
        String[] names=labels.toArray(new String[0]);
        new AlertDialog.Builder(this).setTitle("انتخاب مشتری برای مشاهده سوابق")
            .setItems(names,(d,which)->showCustomerLicenseSummary(ids.get(which),names[which]))
            .setNegativeButton("بستن",null).show();
    }
'''
if "private void showRevocationCustomerPicker()" not in s:
    if s.count(picker_anchor) != 1:
        raise SystemExit("Revocation picker insertion anchor mismatch")
    s = s.replace(picker_anchor,picker_method+picker_anchor,1)

# Include an explicit static guard for the visible entry point.
if 'action("سوابق و ابطال مجوزها"' not in s or "showRevocationCustomerPicker" not in s:
    raise SystemExit("Visible revocation entry point verification failed")

# Persist the final UI changes as well as the earlier database/revocation changes.
main.write_text(s, encoding="utf-8")

persisted = main.read_text(encoding="utf-8")
for token in ('action("سوابق و ابطال مجوزها"', "private void showRevocationCustomerPicker()", "confirmRevokeCustomerLicense"):
    if token not in persisted:
        raise SystemExit("Final source persistence verification failed: " + token)
print("Verified visible license-history/revocation entry point is persisted in MainActivity.java.")
