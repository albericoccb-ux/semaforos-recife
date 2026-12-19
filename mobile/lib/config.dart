/// Endereço da API.
///
/// Com `adb reverse tcp:8000 tcp:8000` (celular por cabo USB ou emulador),
/// o endereço abaixo funciona sem mudar nada.
/// Para outro endereço: flutter run --dart-define=API_URL=http://192.168.0.10:8000
class AppConfig {
  static const String apiBaseUrl = String.fromEnvironment(
    'API_URL',
    defaultValue: 'https://semaforos-recife.onrender.com',
  );
}
