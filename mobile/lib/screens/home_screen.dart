import 'dart:async';

import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:url_launcher/url_launcher.dart';

import '../models/semaforo.dart';
import '../services/api_service.dart';
import '../theme.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _api = ApiService();
  final _controller = TextEditingController();
  Timer? _debounce;
  int _numeroBusca = 0; // para ignorar respostas antigas

  List<Semaforo> _resultados = [];
  bool _carregando = false;
  bool _jaBuscou = false;
  String? _erro;

  @override
  void dispose() {
    _debounce?.cancel();
    _controller.dispose();
    super.dispose();
  }

  void _aoDigitar(String texto) {
    _debounce?.cancel();
    final termo = texto.trim();
    final ehNumero = RegExp(r'^\d+$').hasMatch(termo);
    if (termo.isEmpty || (!ehNumero && termo.length < 2)) {
      setState(() {
        _resultados = [];
        _jaBuscou = false;
        _erro = null;
      });
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 400), () {
      _executar(() => _api.buscar(termo));
    });
  }

  Future<void> _buscarPerto() async {
    FocusScope.of(context).unfocus();
    _controller.clear();
    await _executar(() async {
      final pos = await _obterPosicao();
      return _api.proximos(pos.latitude, pos.longitude);
    });
  }

  Future<Position> _obterPosicao() async {
    if (!await Geolocator.isLocationServiceEnabled()) {
      throw ApiException('Ative a localização do celular.');
    }
    var permissao = await Geolocator.checkPermission();
    if (permissao == LocationPermission.denied) {
      permissao = await Geolocator.requestPermission();
    }
    if (permissao == LocationPermission.denied ||
        permissao == LocationPermission.deniedForever) {
      throw ApiException('Permissão de localização negada.');
    }
    return Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
    );
  }

  Future<void> _executar(Future<List<Semaforo>> Function() acao) async {
    final numero = ++_numeroBusca;
    setState(() {
      _carregando = true;
      _erro = null;
    });
    try {
      final lista = await acao();
      if (!mounted || numero != _numeroBusca) return;
      setState(() {
        _resultados = lista;
        _jaBuscou = true;
        _carregando = false;
      });
    } on ApiException catch (e) {
      if (!mounted || numero != _numeroBusca) return;
      setState(() {
        _erro = e.mensagem;
        _carregando = false;
      });
    } catch (_) {
      if (!mounted || numero != _numeroBusca) return;
      setState(() {
        _erro = 'Algo deu errado. Tente novamente.';
        _carregando = false;
      });
    }
  }

  /// Pergunta como o usuário quer chegar e abre a rota no Google Maps.
  Future<void> _escolherRota(Semaforo s) async {
    final modo = await showModalBottomSheet<String>(
      context: context,
      showDragHandle: true,
      builder: (contextoFolha) {
        Widget opcao(IconData icone, String titulo, String modo) {
          return ListTile(
            leading: Icon(icone, color: AppColors.verde),
            title: Text(titulo),
            onTap: () => Navigator.pop(contextoFolha, modo),
          );
        }

        return SafeArea(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(24, 0, 24, 12),
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Semáforo nº ${s.id}',
                        style: const TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: 16,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(s.descricao),
                      Text(
                        s.bairro,
                        style: const TextStyle(color: Colors.grey),
                      ),
                    ],
                  ),
                ),
              ),
              const Divider(height: 1),
              opcao(Icons.directions_car, 'De carro', 'driving'),
              opcao(Icons.directions_walk, 'A pé', 'walking'),
              opcao(Icons.directions_transit, 'Transporte público', 'transit'),
              const SizedBox(height: 8),
            ],
          ),
        );
      },
    );
    if (modo != null && mounted) {
      await _abrirRota(s, modo);
    }
  }

  Future<void> _abrirRota(Semaforo s, String modo) async {
    final uri = Uri.https('www.google.com', '/maps/dir/', {
      'api': '1',
      'destination': '${s.latitude},${s.longitude}',
      'travelmode': modo,
    });
    var abriu = false;
    try {
      abriu = await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      abriu = false;
    }
    if (!abriu && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Não foi possível abrir o mapa.')),
      );
    }
  }

  String _formatarDistancia(int metros) {
    if (metros < 1000) return '$metros m';
    return '${(metros / 1000).toStringAsFixed(1).replaceAll('.', ',')} km';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            LuzesSemaforo(),
            SizedBox(width: 10),
            Text('Semáforos Recife'),
          ],
        ),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
            child: TextField(
              controller: _controller,
              onChanged: _aoDigitar,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: 'Número, rua, avenida ou bairro',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _controller.text.isEmpty
                    ? null
                    : IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _controller.clear();
                          _aoDigitar('');
                        },
                      ),
                border: const OutlineInputBorder(),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Align(
              alignment: Alignment.centerLeft,
              child: ActionChip(
                avatar: const Icon(Icons.my_location, size: 18),
                label: const Text('Perto de mim'),
                onPressed: _carregando ? null : _buscarPerto,
              ),
            ),
          ),
          const SizedBox(height: 4),
          Expanded(child: _corpo()),
        ],
      ),
    );
  }

  Widget _corpo() {
    if (_carregando) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_erro != null) {
      return _mensagem(Icons.error_outline, _erro!, AppColors.vermelho);
    }
    if (!_jaBuscou) {
      return _mensagem(
        Icons.traffic,
        'Digite o número do semáforo, o nome de uma rua, avenida ou bairro, ou toque em "Perto de mim".',
        AppColors.verde,
      );
    }
    if (_resultados.isEmpty) {
      return _mensagem(
        Icons.search_off,
        'Nenhum semáforo encontrado.',
        AppColors.amarelo,
      );
    }
    return ListView.separated(
      itemCount: _resultados.length,
      separatorBuilder: (context, index) => const Divider(height: 1),
      itemBuilder: (context, i) {
        final s = _resultados[i];
        final distancia =
            s.distanciaM == null ? '' : ' • ${_formatarDistancia(s.distanciaM!)}';
        return ListTile(
          leading: CircleAvatar(
            radius: 22,
            backgroundColor: AppColors.grafite,
            foregroundColor: Colors.white,
            child: Text(
              '${s.id}',
              style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
            ),
          ),
          title: Text(s.descricao),
          subtitle: Text('${s.bairro}$distancia'),
          trailing: const Icon(Icons.directions, color: AppColors.verde),
          onTap: () => _escolherRota(s),
        );
      },
    );
  }

  Widget _mensagem(IconData icone, String texto, Color cor) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icone, size: 56, color: cor),
            const SizedBox(height: 12),
            Text(texto, textAlign: TextAlign.center),
          ],
        ),
      ),
    );
  }
}
