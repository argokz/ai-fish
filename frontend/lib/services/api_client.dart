import "dart:convert";

import "package:http/http.dart" as http;

import "../models/fishing_spot.dart";
import "../models/forecast_models.dart";
import "../models/sync_job.dart";
import "../models/user_profile.dart";

class ApiClient {
  ApiClient({required this.baseUrl, http.Client? httpClient})
      : _httpClient = httpClient ?? http.Client();

  final String baseUrl;
  final http.Client _httpClient;

  Uri _uri(String path, [Map<String, dynamic>? query]) {
    final base = Uri.parse(baseUrl);
    return Uri(
      scheme: base.scheme,
      host: base.host,
      port: base.port,
      path: path,
      queryParameters:
          query?.map((key, value) => MapEntry(key, value?.toString())),
    );
  }

  Future<UserProfile> createOrGetUser({
    required String email,
    String subscriptionLevel = "Pro",
  }) async {
    final response = await _httpClient.post(
      _uri("/v1/users"),
      headers: {"Content-Type": "application/json"},
      body: jsonEncode({
        "email": email,
        "subscription_level": subscriptionLevel,
      }),
    );
    _ensureOk(response, context: "create user");
    return UserProfile.fromJson(_decodeMap(response.body));
  }

  Future<List<FishingSpot>> fetchSpots(String userId) async {
    final response = await _httpClient.get(
      _uri("/v1/spots", {"user_id": userId}),
    );
    _ensureOk(response, context: "fetch spots");
    final body = jsonDecode(response.body) as List<dynamic>;
    return body
        .map((item) => FishingSpot.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<FishingSpot> createSpot({
    required String userId,
    required String name,
    required double latitude,
    required double longitude,
    String? description,
    String category = "Другое",
    bool isPrivate = true,
  }) async {
    final response = await _httpClient.post(
      _uri("/v1/spots"),
      headers: {"Content-Type": "application/json"},
      body: jsonEncode({
        "user_id": userId,
        "name": name,
        "latitude": latitude,
        "longitude": longitude,
        "description": description,
        "category": category,
        "is_private": isPrivate,
      }),
    );
    _ensureOk(response, context: "create spot");
    return FishingSpot.fromJson(_decodeMap(response.body));
  }

  Future<void> deleteSpot({
    required String spotId,
    required String userId,
  }) async {
    final response = await _httpClient.delete(
      _uri("/v1/spots/$spotId", {"user_id": userId}),
    );
    _ensureOk(response, context: "delete spot");
  }

  Future<ForecastResponse> analyzeForecast({
    required double latitude,
    required double longitude,
    required String fishType,
    required String timezone,
    int days = 3,
    bool forceRefresh = false,
    String countryContext = "Казахстан (степная зона)",
  }) async {
    final response = await _httpClient.post(
      _uri("/v1/forecast/analyze"),
      headers: {"Content-Type": "application/json"},
      body: jsonEncode({
        "latitude": latitude,
        "longitude": longitude,
        "fish_type": fishType,
        "timezone": timezone,
        "days": days,
        "force_refresh": forceRefresh,
        "country_context": countryContext,
      }),
    );
    _ensureOk(response, context: "analyze forecast");
    return ForecastResponse.fromJson(_decodeMap(response.body));
  }

  Future<SyncJob> startPreloadSync({
    required String userId,
    required List<String> fishTypes,
    required int days,
    required String timezone,
    required bool forceRefresh,
    List<String>? spotIds,
    String countryContext = "Казахстан (степная зона)",
  }) async {
    final response = await _httpClient.post(
      _uri("/v1/sync/preload"),
      headers: {"Content-Type": "application/json"},
      body: jsonEncode({
        "user_id": userId,
        "fish_types": fishTypes,
        "days": days,
        "timezone": timezone,
        "spot_ids": spotIds,
        "force_refresh": forceRefresh,
        "country_context": countryContext,
      }),
    );
    _ensureOk(response, context: "start preload sync");
    return SyncJob.fromJson(_decodeMap(response.body));
  }

  Future<List<SyncJob>> listSyncJobs({
    required String userId,
    int limit = 20,
  }) async {
    final response = await _httpClient.get(
      _uri("/v1/sync/jobs", {"user_id": userId, "limit": limit}),
    );
    _ensureOk(response, context: "list sync jobs");
    final body = jsonDecode(response.body) as List<dynamic>;
    return body
        .map((item) => SyncJob.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<SyncJob> getSyncJob(String jobId) async {
    final response = await _httpClient.get(_uri("/v1/sync/jobs/$jobId"));
    _ensureOk(response, context: "get sync job");
    return SyncJob.fromJson(_decodeMap(response.body));
  }

  Map<String, dynamic> _decodeMap(String raw) {
    final decoded = jsonDecode(raw);
    if (decoded is! Map<String, dynamic>) {
      throw ApiException("Unexpected payload from server");
    }
    return decoded;
  }

  void _ensureOk(http.Response response, {required String context}) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      return;
    }

    String message = "Request failed ($context): ${response.statusCode}";
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map<String, dynamic> && decoded["detail"] != null) {
        message = "$message - ${decoded["detail"]}";
      }
    } catch (_) {
      // no-op
    }
    throw ApiException(message);
  }
}

class ApiException implements Exception {
  ApiException(this.message);
  final String message;

  @override
  String toString() => message;
}
