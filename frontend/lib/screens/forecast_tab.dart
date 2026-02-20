import "package:flutter/material.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/fishing_spot.dart";
import "../models/forecast_models.dart";
import "../state/app_controller.dart";

class ForecastTab extends StatefulWidget {
  const ForecastTab({super.key});

  @override
  State<ForecastTab> createState() => _ForecastTabState();
}

class _ForecastTabState extends State<ForecastTab> {
  String? _selectedSpotId;

  @override
  Widget build(BuildContext context) {
    return Consumer<AppController>(
      builder: (context, controller, _) {
        final spots = controller.spots;
        _selectedSpotId ??= spots.isNotEmpty ? spots.first.id : null;

        final selectedSpot =
            spots.where((spot) => spot.id == _selectedSpotId).firstOrNull;

        return RefreshIndicator(
          onRefresh: () async {
            if (selectedSpot != null) {
              await controller.loadForecast(
                latitude: selectedSpot.latitude,
                longitude: selectedSpot.longitude,
                forceRefresh: true,
              );
            }
          },
          child: ListView(
            padding: const EdgeInsets.all(12),
            children: [
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      key: ValueKey("fish-${controller.selectedFish}"),
                      initialValue: controller.selectedFish,
                      decoration: const InputDecoration(
                        labelText: "Рыба",
                        border: OutlineInputBorder(),
                      ),
                      items: AppController.fishOptions
                          .map(
                            (fish) => DropdownMenuItem(
                              value: fish,
                              child: Text(fish),
                            ),
                          )
                          .toList(),
                      onChanged: (value) {
                        if (value != null) {
                          controller.updateFish(value);
                        }
                      },
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      key: ValueKey("spot-${_selectedSpotId ?? "none"}"),
                      initialValue: _selectedSpotId,
                      decoration: const InputDecoration(
                        labelText: "Точка",
                        border: OutlineInputBorder(),
                      ),
                      items: spots
                          .map(
                            (spot) => DropdownMenuItem(
                              value: spot.id,
                              child: Text(
                                spot.name,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          )
                          .toList(),
                      onChanged: spots.isEmpty
                          ? null
                          : (value) => setState(() => _selectedSpotId = value),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: controller.isLoadingForecast || selectedSpot == null
                    ? null
                    : () => controller.loadForecast(
                          latitude: selectedSpot.latitude,
                          longitude: selectedSpot.longitude,
                        ),
                icon: controller.isLoadingForecast
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.auto_graph),
                label: const Text("Рассчитать прогноз"),
              ),
              const SizedBox(height: 12),
              if (selectedSpot != null) _buildSpotCard(selectedSpot),
              const SizedBox(height: 8),
              if (controller.forecast == null)
                const Card(
                  child: Padding(
                    padding: EdgeInsets.all(16),
                    child: Text(
                      "Выберите точку и нажмите «Рассчитать прогноз».",
                    ),
                  ),
                )
              else
                ...controller.forecast!.slots
                    .map((slot) => _ForecastSlotCard(slot: slot)),
              if (controller.forecast != null)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    "Источник: ${controller.forecast!.source}",
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildSpotCard(FishingSpot spot) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(spot.name,
                style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 4),
            Text(
              "${spot.latitude.toStringAsFixed(4)}, ${spot.longitude.toStringAsFixed(4)}",
            ),
          ],
        ),
      ),
    );
  }
}

class _ForecastSlotCard extends StatelessWidget {
  const _ForecastSlotCard({required this.slot});

  final ForecastSlot slot;

  @override
  Widget build(BuildContext context) {
    final color = switch (slot.color) {
      "green" => Colors.green,
      "yellow" => Colors.orange,
      _ => Colors.red,
    };
    final dateText = DateFormat("dd.MM.yyyy").format(slot.date);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(
                    color: color,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 8),
                Text("$dateText • ${_slotLabel(slot.slot)}"),
                const Spacer(),
                Text("Индекс: ${slot.score}/10"),
              ],
            ),
            const SizedBox(height: 8),
            Text(slot.summary),
            const SizedBox(height: 6),
            Text("Лучшие часы: ${slot.bestHours.join(", ")}"),
          ],
        ),
      ),
    );
  }

  String _slotLabel(String raw) {
    return switch (raw) {
      "morning" => "утро",
      "day" => "день",
      "evening" => "вечер",
      _ => raw,
    };
  }
}

extension on Iterable<FishingSpot> {
  FishingSpot? get firstOrNull => isEmpty ? null : first;
}
