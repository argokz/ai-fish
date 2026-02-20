import "package:flutter/material.dart";
import "package:provider/provider.dart";

import "../state/app_controller.dart";
import "forecast_tab.dart";
import "map_tab.dart";
import "sync_tab.dart";

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _currentTab = 0;

  static const _tabs = [
    MapTab(),
    ForecastTab(),
    SyncTab(),
  ];

  @override
  Widget build(BuildContext context) {
    return Consumer<AppController>(
      builder: (context, controller, _) {
        return Scaffold(
          appBar: AppBar(
            title: const Text("AI Fishing Assistant"),
            actions: [
              if (controller.user != null)
                Padding(
                  padding: const EdgeInsets.only(right: 12),
                  child: Center(
                    child: Text(
                      controller.user!.email,
                      style: Theme.of(context).textTheme.labelMedium,
                    ),
                  ),
                ),
            ],
          ),
          body: Column(
            children: [
              if (controller.errorText != null)
                MaterialBanner(
                  content: Text(controller.errorText!),
                  leading: const Icon(Icons.info_outline),
                  actions: [
                    TextButton(
                      onPressed: controller.clearError,
                      child: const Text("OK"),
                    ),
                  ],
                ),
              Expanded(child: _tabs[_currentTab]),
            ],
          ),
          bottomNavigationBar: NavigationBar(
            selectedIndex: _currentTab,
            onDestinationSelected: (index) =>
                setState(() => _currentTab = index),
            destinations: const [
              NavigationDestination(
                icon: Icon(Icons.map_outlined),
                selectedIcon: Icon(Icons.map),
                label: "Карта",
              ),
              NavigationDestination(
                icon: Icon(Icons.query_stats_outlined),
                selectedIcon: Icon(Icons.query_stats),
                label: "Прогноз",
              ),
              NavigationDestination(
                icon: Icon(Icons.sync_outlined),
                selectedIcon: Icon(Icons.sync),
                label: "Sync",
              ),
            ],
          ),
        );
      },
    );
  }
}
