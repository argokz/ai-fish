import "dart:convert";

import "package:hive_flutter/hive_flutter.dart";

import "../models/fishing_spot.dart";
import "../models/forecast_models.dart";

class LocalCacheService {
  static const _spotsBoxName = "spots_box";
  static const _forecastBoxName = "forecast_box";

  Future<void> init() async {
    await Hive.initFlutter();
    await Hive.openBox<String>(_spotsBoxName);
    await Hive.openBox<String>(_forecastBoxName);
  }

  Future<void> saveSpots(String userId, List<FishingSpot> spots) async {
    final box = Hive.box<String>(_spotsBoxName);
    await box.put(
      userId,
      jsonEncode(spots.map((spot) => spot.toJson()).toList()),
    );
  }

  List<FishingSpot> loadSpots(String userId) {
    final box = Hive.box<String>(_spotsBoxName);
    final raw = box.get(userId);
    if (raw == null || raw.isEmpty) {
      return const [];
    }

    final decoded = jsonDecode(raw);
    if (decoded is! List<dynamic>) {
      return const [];
    }
    return decoded
        .map((item) => FishingSpot.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<void> saveForecast(
    String key,
    ForecastResponse forecast,
  ) async {
    final box = Hive.box<String>(_forecastBoxName);
    await box.put(key, jsonEncode(forecast.toJson()));
  }

  ForecastResponse? loadForecast(String key) {
    final box = Hive.box<String>(_forecastBoxName);
    final raw = box.get(key);
    if (raw == null || raw.isEmpty) {
      return null;
    }
    final decoded = jsonDecode(raw);
    if (decoded is! Map<String, dynamic>) {
      return null;
    }
    return ForecastResponse.fromJson(decoded);
  }
}
