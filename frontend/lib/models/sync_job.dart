class SyncJob {
  const SyncJob({
    required this.id,
    required this.userId,
    required this.status,
    required this.fishTypes,
    required this.days,
    required this.timezone,
    required this.spotIds,
    required this.countryContext,
    required this.forceRefresh,
    required this.totalTargets,
    required this.processedTargets,
    required this.successTargets,
    required this.failedTargets,
    required this.createdAt,
    required this.startedAt,
    required this.finishedAt,
    required this.error,
  });

  final String id;
  final String userId;
  final String status;
  final List<String> fishTypes;
  final int days;
  final String timezone;
  final List<String> spotIds;
  final String countryContext;
  final bool forceRefresh;
  final int totalTargets;
  final int processedTargets;
  final int successTargets;
  final int failedTargets;
  final DateTime createdAt;
  final DateTime? startedAt;
  final DateTime? finishedAt;
  final String? error;

  factory SyncJob.fromJson(Map<String, dynamic> json) {
    final fish = (json["fish_types"] as List<dynamic>? ?? <dynamic>[])
        .map((item) => item.toString())
        .toList();
    final spots = (json["spot_ids"] as List<dynamic>? ?? <dynamic>[])
        .map((item) => item.toString())
        .toList();

    return SyncJob(
      id: json["id"] as String,
      userId: json["user_id"] as String,
      status: json["status"] as String,
      fishTypes: fish,
      days: (json["days"] as num).toInt(),
      timezone: json["timezone"] as String,
      spotIds: spots,
      countryContext: json["country_context"] as String? ?? "",
      forceRefresh: json["force_refresh"] as bool? ?? false,
      totalTargets: (json["total_targets"] as num? ?? 0).toInt(),
      processedTargets: (json["processed_targets"] as num? ?? 0).toInt(),
      successTargets: (json["success_targets"] as num? ?? 0).toInt(),
      failedTargets: (json["failed_targets"] as num? ?? 0).toInt(),
      createdAt: DateTime.tryParse(json["created_at"] as String? ?? "") ??
          DateTime.fromMillisecondsSinceEpoch(0),
      startedAt: DateTime.tryParse(json["started_at"] as String? ?? ""),
      finishedAt: DateTime.tryParse(json["finished_at"] as String? ?? ""),
      error: json["error"] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      "id": id,
      "user_id": userId,
      "status": status,
      "fish_types": fishTypes,
      "days": days,
      "timezone": timezone,
      "spot_ids": spotIds,
      "country_context": countryContext,
      "force_refresh": forceRefresh,
      "total_targets": totalTargets,
      "processed_targets": processedTargets,
      "success_targets": successTargets,
      "failed_targets": failedTargets,
      "created_at": createdAt.toIso8601String(),
      "started_at": startedAt?.toIso8601String(),
      "finished_at": finishedAt?.toIso8601String(),
      "error": error,
    };
  }

  bool get isRunning => status == "queued" || status == "running";

  double get progress {
    if (totalTargets <= 0) {
      return 0;
    }
    return processedTargets / totalTargets;
  }
}
