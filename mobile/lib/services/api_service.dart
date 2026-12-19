import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../config.dart';
import '../models/semaforo.dart';

class ApiException implements Exception {
  ApiException(this.mensagem);
  final String mensagem;

  @override
  String toString() => mensagem;
}

class ApiService {
  ApiService({http.Client? client}) : _client = client ?? http.Client();

  final http.Client _client;

  Future<List<Semaforo>> buscar(String texto, {int limite = 50}) {
    return _get('/semaforos', {'q': texto, 'limit': '$limite'});
  }

  Future<List<Semaforo>> proximos(
    double lat,
    double lon, {
    int raioM = 1000,
    int limite = 20,
  }) {
    return _get('/semaforos/proximos', {
      'lat': '$lat',
      'lon': '$lon',
      'raio_m': '$raioM',
      'limite': '$limite',
    });
  }

  Future<List<Semaforo>> _get(
    String caminho,
    Map<String, String> params,
  ) async {
    final uri = Uri.parse(AppConfig.apiBaseUrl)
        .replace(path: caminho, queryParameters: params);
    try {
      final resp = await _client.get(uri).timeout(const Duration(seconds: 60));
      if (resp.statusCode != 200) {
        throw ApiException(
          'O servidor respondeu com erro (${resp.statusCode}).',
        );
      }
      final dados = jsonDecode(utf8.decode(resp.bodyBytes)) as List<dynamic>;
      return dados
          .map((e) => Semaforo.fromJson(e as Map<String, dynamic>))
          .toList();
    } on TimeoutException {
      throw ApiException('O servidor demorou demais para responder.');
    } on SocketException {
      throw ApiException('Não foi possível conectar ao servidor.');
    } on http.ClientException {
      throw ApiException('Não foi possível conectar ao servidor.');
    }
  }
}
