class UserProfile {
  const UserProfile({
    required this.id,
    required this.email,
    required this.subscriptionLevel,
    required this.createdAt,
  });

  final String id;
  final String email;
  final String subscriptionLevel;
  final DateTime createdAt;

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: json["id"] as String,
      email: json["email"] as String,
      subscriptionLevel: json["subscription_level"] as String? ?? "Free",
      createdAt: DateTime.tryParse(json["created_at"] as String? ?? "") ??
          DateTime.fromMillisecondsSinceEpoch(0),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      "id": id,
      "email": email,
      "subscription_level": subscriptionLevel,
      "created_at": createdAt.toIso8601String(),
    };
  }
}
