from pathlib import Path

main = Path("app/src/main/java/com/nosa/licensemanager/MainActivity.java")
issuer = Path("app/src/main/java/com/nosa/licensemanager/LicenseIssuer.java")
policy = Path("app/src/main/java/com/nosa/licensemanager/DeviceRegistrationPolicy.java")

policy_source = """package com.nosa.licensemanager;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;

/** Case-insensitive normalization and capacity rules for registered device fingerprints. */
public final class DeviceRegistrationPolicy {
    private DeviceRegistrationPolicy() {}

    public static String normalizeFingerprint(String value) {
        if (value == null) throw new IllegalArgumentException("شناسه دستگاه خالی است.");
        String normalized = value.trim();
        if (!normalized.matches("(?i)[0-9a-f]{64}"))
            throw new IllegalArgumentException("شناسه دستگاه معتبر نیست.");
        return normalized.toUpperCase(Locale.US);
    }

    public static List<String> mergeFingerprints(Collection<String> first, Collection<String> second) {
        LinkedHashSet<String> unique = new LinkedHashSet<>();
        addAll(unique, first);
        addAll(unique, second);
        return new ArrayList<>(unique);
    }

    private static void addAll(LinkedHashSet<String> target, Collection<String> values) {
        if (values == null) return;
        for (String value : values) target.add(normalizeFingerprint(value));
    }

    public static boolean containsFingerprint(Collection<String> values, String candidate) {
        String normalized = normalizeFingerprint(candidate);
        if (values == null) return false;
        for (String value : values)
            if (normalized.equals(normalizeFingerprint(value))) return true;
        return false;
    }

    public static boolean hasCapacity(int registeredCount, int maxDevices) {
        return maxDevices > 0 && registeredCount >= 0 && registeredCount < maxDevices;
    }
}
"""

if policy.exists():
    current = policy.read_text(encoding="utf-8")
    if current != policy_source:
        raise SystemExit("DeviceRegistrationPolicy already exists with different content")
else:
    policy.write_text(policy_source, encoding="utf-8")

m = main.read_text(encoding="utf-8")
i = issuer.read_text(encoding="utf-8")

old_saved = '''            org.json.JSONArray savedDevices=saved.optJSONArray("fingerprints");if(savedDevices!=null)for(int i=0;i<savedDevices.length();i++){String fp=savedDevices.optString(i,"");if(!fp.isEmpty()&&!combined.contains(fp))combined.add(fp);}
        }catch(Exception ignored){}
        for(String fp:lic.fingerprints)if(!combined.contains(fp))combined.add(fp);
        if(combined.contains(req.fingerprint)){'''
new_saved = '''            org.json.JSONArray savedDevices=saved.optJSONArray("fingerprints");if(savedDevices!=null)for(int i=0;i<savedDevices.length();i++){String fp=savedDevices.optString(i,"");if(!fp.isEmpty()){String normalized=DeviceRegistrationPolicy.normalizeFingerprint(fp);if(!combined.contains(normalized))combined.add(normalized);}}
        }catch(Exception ignored){}
        for(String fp:lic.fingerprints){String normalized=DeviceRegistrationPolicy.normalizeFingerprint(fp);if(!combined.contains(normalized))combined.add(normalized);}
        if(DeviceRegistrationPolicy.containsFingerprint(combined,req.fingerprint)){'''
if old_saved in m:
    m = m.replace(old_saved, new_saved, 1)
elif new_saved not in m:
    raise SystemExit("Could not locate the saved/signed fingerprint merge block")

old_capacity = "        if(combined.size()>=lic.maxDevices){"
new_capacity = "        if(!DeviceRegistrationPolicy.hasCapacity(combined.size(),lic.maxDevices)){"
if old_capacity in m:
    m = m.replace(old_capacity, new_capacity, 1)
elif new_capacity not in m:
    raise SystemExit("Could not locate the device-capacity check")

old_add = "        combined.add(req.fingerprint);"
new_add = "        combined.add(DeviceRegistrationPolicy.normalizeFingerprint(req.fingerprint));"
if old_add in m:
    m = m.replace(old_add, new_add, 1)
elif new_add not in m:
    raise SystemExit("Could not locate the new-device fingerprint insertion")

old_req = '        r.fingerprint = first(json, "DeviceFingerprint", "deviceFingerprint").trim();'
new_req = '        r.fingerprint = DeviceRegistrationPolicy.normalizeFingerprint(first(json, "DeviceFingerprint", "deviceFingerprint").trim());'
if old_req in i:
    i = i.replace(old_req, new_req, 1)
elif new_req not in i:
    raise SystemExit("Could not locate activation-request fingerprint parsing")

old_license = '            fingerprintList.add(value);'
new_license = '            fingerprintList.add(DeviceRegistrationPolicy.normalizeFingerprint(value));'
if old_license in i:
    i = i.replace(old_license, new_license, 1)
elif new_license not in i:
    raise SystemExit("Could not locate signed-license fingerprint parsing")

main.write_text(m, encoding="utf-8")
issuer.write_text(i, encoding="utf-8")
print("Device fingerprint normalization and capacity policy applied.")
