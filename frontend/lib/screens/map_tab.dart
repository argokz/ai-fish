import "package:flutter/material.dart";
import "package:flutter_map/flutter_map.dart";
import "package:latlong2/latlong.dart";
import "package:provider/provider.dart";

import "../state/app_controller.dart";
import "../widgets/spot_editor_dialog.dart";

class MapTab extends StatefulWidget {
  const MapTab({super.key});

  @override
  State<MapTab> createState() => _MapTabState();
}

class _MapTabState extends State<MapTab> {
  final MapController _mapController = MapController();
  LatLng _selectedPoint = const LatLng(51.1694, 71.4491);

  @override
  Widget build(BuildContext context) {
    return Consumer<AppController>(
      builder: (context, controller, _) {
        final markers = controller.spots
            .map(
              (spot) => Marker(
                width: 40,
                height: 40,
                point: LatLng(spot.latitude, spot.longitude),
                child: Tooltip(
                  message: "${spot.name}\n${spot.category ?? ""}",
                  child: const Icon(
                    Icons.location_on,
                    color: Colors.redAccent,
                    size: 34,
                  ),
                ),
              ),
            )
            .toList();

        return Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 10, 12, 8),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      "Точек: ${controller.spots.length} | Центр: "
                      "${_selectedPoint.latitude.toStringAsFixed(4)}, "
                      "${_selectedPoint.longitude.toStringAsFixed(4)}",
                    ),
                  ),
                  IconButton(
                    onPressed: controller.isLoadingSpots
                        ? null
                        : controller.refreshSpots,
                    icon: const Icon(Icons.refresh),
                  ),
                ],
              ),
            ),
            Expanded(
              child: FlutterMap(
                mapController: _mapController,
                options: MapOptions(
                  initialCenter: _selectedPoint,
                  initialZoom: 9,
                  onTap: (_, point) => setState(() => _selectedPoint = point),
                ),
                children: [
                  TileLayer(
                    urlTemplate:
                        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                    userAgentPackageName: "com.argokz.ai_fish_frontend",
                  ),
                  MarkerLayer(
                    markers: [
                      ...markers,
                      Marker(
                        width: 36,
                        height: 36,
                        point: _selectedPoint,
                        child: const Icon(
                          Icons.add_location_alt,
                          color: Colors.blueAccent,
                          size: 28,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () => _mapController.move(_selectedPoint, 11),
                      icon: const Icon(Icons.my_location),
                      label: const Text("К выбранной точке"),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: () => _createSpot(context),
                      icon: const Icon(Icons.add),
                      label: const Text("Сохранить точку"),
                    ),
                  ),
                ],
              ),
            ),
          ],
        );
      },
    );
  }

  Future<void> _createSpot(BuildContext context) async {
    final result = await showDialog<SpotEditorResult>(
      context: context,
      builder: (_) => const SpotEditorDialog(),
    );
    if (result == null || !context.mounted) {
      return;
    }

    final controller = context.read<AppController>();
    await controller.addSpot(
      name: result.name,
      latitude: _selectedPoint.latitude,
      longitude: _selectedPoint.longitude,
      description: result.description,
      category: result.category,
    );
  }
}
