package com.motionsalt.saltyflaw;

import android.content.Context;
import android.content.pm.PackageInfo;
import android.os.Build;

/**
 * Single runtime helper for SaltyFlaw branding, version display, and attribution.
 * The display name is read from @string/app_name (sourced from branding/app_name.txt).
 */
public final class SaltyFlawBranding {
    public static final String APPLICATION_ID = "com.motionsalt.saltyflaw";
    public static final String ATTRIBUTION = "Based on KeyFlaw";
    private static final String DEFAULT_APP_NAME = "SaltyFlaw";

    private SaltyFlawBranding() {}

    public static String getAppName(Context context) {
        if (context == null) {
            return DEFAULT_APP_NAME;
        }
        try {
            int resId = context.getResources().getIdentifier(
                    "app_name", "string", context.getPackageName());
            if (resId != 0) {
                String value = context.getString(resId);
                if (value != null && !value.trim().isEmpty()) {
                    return value.trim();
                }
            }
        } catch (Throwable ignored) {
        }
        return DEFAULT_APP_NAME;
    }

    public static String getAboutDisplayLabel(Context context) {
        return formatAboutLabel(getAppName(context));
    }

    public static String formatAboutLabel(String appName) {
        String safeName = (appName == null || appName.trim().isEmpty())
                ? DEFAULT_APP_NAME : appName.trim();
        return safeName + " (" + ATTRIBUTION + ")";
    }

    public static String appendAboutCredit(String versionLine) {
        if (versionLine == null || versionLine.trim().isEmpty()) {
            return DEFAULT_APP_NAME + " (" + ATTRIBUTION + ")";
        }
        if (versionLine.contains("KeyFlaw") || versionLine.contains("Keyflaw")) {
            return versionLine;
        }
        return versionLine + " \u00b7 " + DEFAULT_APP_NAME + " (" + ATTRIBUTION + ")";
    }

    public static String getVersionName(Context context, String fallback) {
        if (context != null) {
            try {
                PackageInfo info = context.getPackageManager().getPackageInfo(
                        context.getPackageName(), 0);
                if (info != null && info.versionName != null && !info.versionName.isEmpty()) {
                    return info.versionName;
                }
            } catch (Throwable ignored) {
            }
        }
        return fallback != null ? fallback : "1.0.0";
    }

    public static long getVersionCode(Context context, long fallback) {
        if (context != null) {
            try {
                PackageInfo info = context.getPackageManager().getPackageInfo(
                        context.getPackageName(), 0);
                if (info != null) {
                    if (Build.VERSION.SDK_INT >= 28) {
                        return info.getLongVersionCode();
                    }
                    return info.versionCode;
                }
            } catch (Throwable ignored) {
            }
        }
        return fallback;
    }
}
