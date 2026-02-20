class ForecastSlot {
  const ForecastSlot({
    required this.date,
    required this.slot,
    required this.score,
    required this.color,
    required this.summary,
    required this.bestHours,
    required this.provider,
    required this.generatedAt,
  });

  final DateTime date;
  final String slot;
  final int score;
  final String color;
  final String summary;
  final List<String> bestHours;
  final String provider;
  final DateTime generatedAt;

  factory ForecastSlot.fromJson(Map<String, dynamic> json) {
    final hours = (json["best_hours"] as List<dynamic>? ?? <dynamic>[])
        .map((item) => item.toString())
        .toList();
    return ForecastSlot(
      date: DateTime.tryParse(json["date"] as String? ?? "") ??
          DateTime.fromMillisecondsSinceEpoch(0),
      slot: json["slot"] as String,
      score: (json["score"] as num).toInt(),
      color: json["color"] as String,
      summary: json["summary"] as String,
      bestHours: hours,
      provider: json["provider"] as String,
      generatedAt: DateTime.tryParse(json["generated_at"] as String? ?? "") ??
          DateTime.fromMillisecondsSinceEpoch(0),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      "date": date.toIso8601String().split("T").first,
      "slot": slot,
      "score": score,
      "color": color,
      "summary": summary,
      "best_hours": bestHours,
      "provider": provider,
      "generated_at": generatedAt.toIso8601String(),
    };
  }
}

class ForecastResponse {
  const ForecastResponse({
    required this.source,
    required this.locationHash,
    required this.fishType,
    required this.days,
    required this.slots,
  });

  final String source;
  final String locationHash;
  final String fishType;
  final int days;
  final List<ForecastSlot> slots;

  factory ForecastResponse.fromJson(Map<String, dynamic> json) {
    final rawSlots = json["slots"] as List<dynamic>? ?? <dynamic>[];
    return ForecastResponse(
      source: json["source"] as String,
      locationHash: json["location_hash"] as String,
      fishType: json["fish_type"] as String,
      days: (json["days"] as num).toInt(),
      slots: rawSlots
          .map((item) => ForecastSlot.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      "source": source,
      "location_hash": locationHash,
      "fish_type": fishType,
      "days": days,
      "slots": slots.map((slot) => slot.toJson()).toList(),
    };
  }
}
