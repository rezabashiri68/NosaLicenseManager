package com.nosa.licensemanager;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;

public final class DeviceRegistrationPolicyTest {
    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    private static void rejects(Runnable action, String message) {
        try {
            action.run();
            throw new AssertionError(message);
        } catch (IllegalArgumentException expected) {
            // Expected validation failure.
        }
    }

    public static void main(String[] args) {
        String lower = "abcdef0123456789".repeat(4);
        String upper = lower.toUpperCase(java.util.Locale.US);

        check(DeviceRegistrationPolicy.normalizeFingerprint(lower).equals(upper),
                "Fingerprint must normalize to uppercase.");
        check(DeviceRegistrationPolicy.containsFingerprint(
                Collections.singletonList(upper), lower),
                "The same fingerprint with different letter case must be detected.");

        List<String> merged = DeviceRegistrationPolicy.mergeFingerprints(
                Arrays.asList(lower), Arrays.asList(upper));
        check(merged.size() == 1, "Duplicate fingerprints must be merged only once.");
        check(DeviceRegistrationPolicy.hasCapacity(1, 2),
                "One registered device must leave capacity in a two-device license.");
        check(!DeviceRegistrationPolicy.hasCapacity(2, 2),
                "A full two-device license must reject a third device.");
        check(!DeviceRegistrationPolicy.hasCapacity(3, 2),
                "An over-capacity license must fail closed.");
        check(!DeviceRegistrationPolicy.hasCapacity(0, 0),
                "An invalid zero-device limit must fail closed.");
        rejects(() -> DeviceRegistrationPolicy.normalizeFingerprint("ABC123"),
                "Malformed fingerprints must be rejected.");

        System.out.println("Device registration policy tests passed.");
    }
}
