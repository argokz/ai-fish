import "package:flutter/material.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/sync_job.dart";
import "../state/app_controller.dart";

class SyncTab extends StatefulWidget {
  const SyncTab({super.key});

  @override
  State<SyncTab> createState() => _SyncTabState();
}

class _SyncTabState extends State<SyncTab> {
  final Set<String> _fishSelection = {"Щука"};
  bool _forceRefresh = false;

  @override
  Widget build(BuildContext context) {
    return Consumer<AppController>(
      builder: (context, controller, _) {
        return RefreshIndicator(
          onRefresh: controller.refreshSyncJobs,
          child: ListView(
            padding: const EdgeInsets.all(12),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        "Оффлайн-подготовка",
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        children: AppController.fishOptions.map((fish) {
                          final selected = _fishSelection.contains(fish);
                          return FilterChip(
                            label: Text(fish),
                            selected: selected,
                            onSelected: (value) {
                              setState(() {
                                if (value) {
                                  _fishSelection.add(fish);
                                } else if (_fishSelection.length > 1) {
                                  _fishSelection.remove(fish);
                                }
                              });
                            },
                          );
                        }).toList(),
                      ),
                      const SizedBox(height: 8),
                      SwitchListTile(
                        contentPadding: EdgeInsets.zero,
                        title: const Text("Обновить, даже если есть кэш"),
                        value: _forceRefresh,
                        onChanged: (value) =>
                            setState(() => _forceRefresh = value),
                      ),
                      const SizedBox(height: 8),
                      FilledButton.icon(
                        onPressed: controller.isStartingSync
                            ? null
                            : () => controller.startPreloadSync(
                                  fishTypes: _fishSelection.toList(),
                                  forceRefresh: _forceRefresh,
                                ),
                        icon: controller.isStartingSync
                            ? const SizedBox(
                                width: 16,
                                height: 16,
                                child:
                                    CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.cloud_download),
                        label: const Text("Запустить preload-sync"),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Text(
                    "Задачи sync",
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  const Spacer(),
                  IconButton(
                    onPressed: controller.refreshSyncJobs,
                    icon: const Icon(Icons.refresh),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              if (controller.syncJobs.isEmpty)
                const Card(
                  child: Padding(
                    padding: EdgeInsets.all(14),
                    child: Text("Пока нет задач sync."),
                  ),
                )
              else
                ...controller.syncJobs.map((job) => _SyncJobCard(job: job)),
            ],
          ),
        );
      },
    );
  }
}

class _SyncJobCard extends StatelessWidget {
  const _SyncJobCard({required this.job});

  final SyncJob job;

  @override
  Widget build(BuildContext context) {
    final created = DateFormat("dd.MM HH:mm").format(job.createdAt);
    final progress = job.totalTargets == 0 ? 0.0 : job.progress;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                _StatusPill(status: job.status),
                const SizedBox(width: 8),
                Expanded(child: Text("Создано: $created")),
                Text("ID: ${job.id.substring(0, 8)}"),
              ],
            ),
            const SizedBox(height: 10),
            Text("Рыба: ${job.fishTypes.join(", ")}"),
            Text("Обработано: ${job.processedTargets}/${job.totalTargets}"),
            const SizedBox(height: 8),
            LinearProgressIndicator(value: progress),
            if (job.error != null && job.error!.isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(
                "Ошибка: ${job.error}",
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _StatusPill extends StatelessWidget {
  const _StatusPill({required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final color = switch (status) {
      "completed" => Colors.green,
      "partial" => Colors.orange,
      "failed" => Colors.red,
      "running" => Colors.blue,
      _ => Colors.grey,
    };

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        border: Border.all(color: color),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        status,
        style: TextStyle(
          fontWeight: FontWeight.w600,
          color: color,
        ),
      ),
    );
  }
}
