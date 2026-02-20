import "package:flutter/foundation.dart";

class ApiConfig {
  static String get baseUrl {
    const fromDefine = String.fromEnvironment("API_BASE_URL");
    if (fromDefine.isNotEmpty) {
      return fromDefine;
    }

    if (kIsWeb) {
      return "http://localhost:8010";
    }

    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
        return "http://10.0.2.2:8010";
      default:
        return "http://localhost:8010";
    }
  }
}
