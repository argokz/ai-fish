import "package:flutter/material.dart";
import "package:provider/provider.dart";

import "config/api_config.dart";
import "screens/home_screen.dart";
import "services/api_client.dart";
import "services/local_cache.dart";
import "state/app_controller.dart";

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  final apiClient = ApiClient(baseUrl: ApiConfig.baseUrl);
  final cacheService = LocalCacheService();
  final controller = AppController(
    apiClient: apiClient,
    cacheService: cacheService,
  );
  await controller.init();

  runApp(AIFishApp(controller: controller));
}

class AIFishApp extends StatelessWidget {
  const AIFishApp({super.key, required this.controller});

  final AppController controller;

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider.value(
      value: controller,
      child: MaterialApp(
        title: "AI Fishing Assistant",
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF007A5A)),
          useMaterial3: true,
        ),
        home: const HomeScreen(),
      ),
    );
  }
}
