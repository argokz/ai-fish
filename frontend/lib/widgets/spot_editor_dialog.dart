import "package:flutter/material.dart";

class SpotEditorResult {
  const SpotEditorResult({
    required this.name,
    required this.category,
    required this.description,
  });

  final String name;
  final String category;
  final String? description;
}

class SpotEditorDialog extends StatefulWidget {
  const SpotEditorDialog({super.key});

  static const List<String> categories = [
    "Яма",
    "Свал",
    "Коряжник",
    "Стоянка",
    "Другое",
  ];

  @override
  State<SpotEditorDialog> createState() => _SpotEditorDialogState();
}

class _SpotEditorDialogState extends State<SpotEditorDialog> {
  final _nameController = TextEditingController();
  final _descriptionController = TextEditingController();
  String _category = SpotEditorDialog.categories.last;

  @override
  void dispose() {
    _nameController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text("Новая точка"),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: _nameController,
              decoration: const InputDecoration(
                labelText: "Название",
                hintText: "Например, Бровка у камыша",
              ),
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              initialValue: _category,
              items: SpotEditorDialog.categories
                  .map((category) => DropdownMenuItem<String>(
                        value: category,
                        child: Text(category),
                      ))
                  .toList(),
              onChanged: (value) {
                if (value == null) {
                  return;
                }
                setState(() => _category = value);
              },
              decoration: const InputDecoration(labelText: "Категория"),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _descriptionController,
              maxLines: 3,
              decoration: const InputDecoration(
                labelText: "Описание",
                hintText: "Глубина, приманка, время",
              ),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text("Отмена"),
        ),
        FilledButton(
          onPressed: () {
            final name = _nameController.text.trim();
            if (name.isEmpty) {
              return;
            }
            Navigator.of(context).pop(
              SpotEditorResult(
                name: name,
                category: _category,
                description: _descriptionController.text.trim().isEmpty
                    ? null
                    : _descriptionController.text.trim(),
              ),
            );
          },
          child: const Text("Сохранить"),
        ),
      ],
    );
  }
}
