class Semaforo {
  const Semaforo({
    required this.id,
    required this.descricao,
    required this.bairro,
    required this.latitude,
    required this.longitude,
    required this.empresa,
    this.rede,
    this.distanciaM,
  });

  final int id;
  final String descricao;
  final String bairro;
  final double latitude;
  final double longitude;
  final String empresa;
  final String? rede;

  /// Só vem preenchido na busca "Perto de mim".
  final int? distanciaM;

  factory Semaforo.fromJson(Map<String, dynamic> json) {
    return Semaforo(
      id: json['id'] as int,
      descricao: json['descricao'] as String,
      bairro: json['bairro'] as String,
      latitude: (json['latitude'] as num).toDouble(),
      longitude: (json['longitude'] as num).toDouble(),
      empresa: json['empresa'] as String,
      rede: json['rede'] as String?,
      distanciaM: json['distancia_m'] as int?,
    );
  }
}
