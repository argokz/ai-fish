import "dart:async";

import "package:flutter/foundation.dart";

import "../models/fishing_spot.dart";
import "../models/forecast_models.dart";
import "../models/sync_job.dart";
import "../models/user_profile.dart";
import "../services/api_client.dart";
import "../services/local_cache.dart";

class AppController extends ChangeNotifier {
  AppController({
    required ApiClient apiClient,
    required LocalCacheService cacheService,
  })  : _apiClient = apiClient,
        _cacheService = cacheService;

  final ApiClient _apiClient;
  final LocalCacheService _cacheService;

  static const List<String> fishOptions = ["Щука", "Судак", "Карп", "Карась"];
  static const String defaultEmail = "angler@example.com";

  UserProfile? user;
  List<FishingSpot> spots = const [];
  ForecastResponse? forecast;
  List<SyncJob> syncJobs = const [];

  String selectedFish = "Щука";
  bool isReady = false;
  bool isLoadingSpots = false;
  bool isLoadingForecast = false;
  bool isStartingSync = false;
  String? errorText;

  Timer? _syncPollTimer;

  Future<void> init() async {
    if (isReady) {
      return;
    }

    try {
      await _cacheService.init();
      user = await _apiClient.createOrGetUser(email: defaultEmail);
      await refreshSpots();
      await refreshSyncJobs();
      isReady = true;
      _startSyncPolling();
    } catch (e) {
      errorText = "Ошибка инициализации: $e";
    }
    notifyListeners();
  }

  Future<void> refreshSpots() async {
    if (user == null) {
      return;
    }

    isLoadingSpots = true;
    notifyListeners();

    try {
      final remoteSpots = await _apiClient.fetchSpots(user!.id);
      spots = remoteSpots;
      await _cacheService.saveSpots(user!.id, spots);
      errorText = null;
    } catch (e) {
      spots = _cacheService.loadSpots(user!.id);
      errorText = "Не удалось загрузить точки из сети. Показан оффлайн-кэш.";
    } finally {
      isLoadingSpots = false;
      notifyListeners();
    }
  }

  Future<void> addSpot({
    required String name,
    required double latitude,
    required double longitude,
    String? description,
    String category = "Другое",
  }) async {
    if (user == null) {
      return;
    }

    try {
      final created = await _apiClient.createSpot(
        userId: user!.id,
        name: name,
        latitude: latitude,
        longitude: longitude,
        description: description,
        category: category,
      );
      spots = [created, ...spots];
      await _cacheService.saveSpots(user!.id, spots);
      errorText = null;
    } catch (e) {
      errorText = "Не удалось сохранить точку: $e";
    }
    notifyListeners();
  }

  Future<void> removeSpot(String spotId) async {
    if (user == null) {
      return;
    }

    try {
      await _apiClient.deleteSpot(spotId: spotId, userId: user!.id);
      spots = spots.where((spot) => spot.id != spotId).toList();
      await _cacheService.saveSpots(user!.id, spots);
      errorText = null;
    } catch (e) {
      errorText = "Не удалось удалить точку: $e";
    }
    notifyListeners();
  }

  Future<void> loadForecast({
    required double latitude,
    required double longitude,
    String timezone = "Asia/Almaty",
    bool forceRefresh = false,
  }) async {
    isLoadingForecast = true;
    notifyListeners();

    final cacheKey = _forecastCacheKey(
      latitude: latitude,
      longitude: longitude,
      fish: selectedFish,
    );

    try {
      final fresh = await _apiClient.analyzeForecast(
        latitude: latitude,
        longitude: longitude,
        fishType: selectedFish,
        timezone: timezone,
        forceRefresh: forceRefresh,
      );
      forecast = fresh;
      await _cacheService.saveForecast(cacheKey, fresh);
      errorText = null;
    } catch (e) {
      final cached = _cacheService.loadForecast(cacheKey);
      if (cached != null) {
        forecast = cached;
        errorText = "Сеть недоступна. Показан сохраненный прогноз.";
      } else {
        errorText = "Не удалось получить прогноз: $e";
      }
    } finally {
      isLoadingForecast = false;
      notifyListeners();
    }
  }

  Future<void> startPreloadSync({
    List<String>? fishTypes,
    int days = 3,
    String timezone = "Asia/Almaty",
    bool forceRefresh = false,
  }) async {
    if (user == null) {
      return;
    }

    isStartingSync = true;
    notifyListeners();

    try {
      final job = await _apiClient.startPreloadSync(
        userId: user!.id,
        fishTypes: fishTypes ?? [selectedFish],
        days: days,
        timezone: timezone,
        forceRefresh: forceRefresh,
      );
      syncJobs = [job, ...syncJobs];
      errorText = null;
    } catch (e) {
      errorText = "Не удалось запустить sync: $e";
    } finally {
      isStartingSync = false;
      notifyListeners();
    }
  }

  Future<void> refreshSyncJobs() async {
    if (user == null) {
      return;
    }
    try {
      syncJobs = await _apiClient.listSyncJobs(userId: user!.id);
      notifyListeners();
    } catch (_) {
      // Soft fail: keep previous jobs.
    }
  }

  void updateFish(String fish) {
    selectedFish = fish;
    notifyListeners();
  }

  void clearError() {
    errorText = null;
    notifyListeners();
  }

  String _forecastCacheKey({
    required double latitude,
    required double longitude,
    required String fish,
  }) {
    final lat = latitude.toStringAsFixed(3);
    final lon = longitude.toStringAsFixed(3);
    return "$fish:$lat:$lon";
  }

  void _startSyncPolling() {
    _syncPollTimer?.cancel();
    _syncPollTimer = Timer.periodic(const Duration(seconds: 6), (_) {
      final hasRunning = syncJobs.any((job) => job.isRunning);
      if (hasRunning || syncJobs.isEmpty) {
        refreshSyncJobs();
      }
    });
  }

  @override
  void dispose() {
    _syncPollTimer?.cancel();
    super.dispose();
  }
}
