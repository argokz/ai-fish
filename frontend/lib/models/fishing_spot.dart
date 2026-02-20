class FishingSpot {
  const FishingSpot({
    required this.id,
    required this.userId,
    required this.name,
    required this.latitude,
    required this.longitude,
    required this.description,
    required this.category,
    required this.isPrivate,
    required this.createdAt,
  });

  final String id;
  final String userId;
  final String name;
  final double latitude;
  final double longitude;
  final String? description;
  final String? category;
  final bool isPrivate;
  final DateTime createdAt;

  factory FishingSpot.fromJson(Map<String, dynamic> json) {
    return FishingSpot(
      id: json["id"] as String,
      userId: json["user_id"] as String,
      name: json["name"] as String,
      latitude: (json["latitude"] as num).toDouble(),
      longitude: (json["longitude"] as num).toDouble(),
      description: json["description"] as String?,
      category: json["category"] as String?,
      isPrivate: json["is_private"] as bool? ?? true,
      createdAt: DateTime.tryParse(json["created_at"] as String? ?? "") ??
          DateTime.fromMillisecondsSinceEpoch(0),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      "id": id,
      "user_id": userId,
      "name": name,
      "latitude": latitude,
      "longitude": longitude,
      "description": description,
      "category": category,
      "is_private": isPrivate,
      "created_at": createdAt.toIso8601String(),
    };
  }
}
