import 'package:flutter/material.dart';

class AppColors {
  static const vermelho = Color(0xFFE53935);
  static const amarelo = Color(0xFFFDD835);
  static const verde = Color(0xFF43A047);
  static const grafite = Color(0xFF263238);
}

ThemeData criarTema() {
  final esquema = ColorScheme.fromSeed(
    seedColor: AppColors.verde,
    error: AppColors.vermelho,
  );
  return ThemeData(
    useMaterial3: true,
    colorScheme: esquema,
    appBarTheme: const AppBarTheme(
      backgroundColor: AppColors.grafite,
      foregroundColor: Colors.white,
    ),
  );
}

/// As três luzes do semáforo (vermelho, amarelo e verde), em miniatura.
class LuzesSemaforo extends StatelessWidget {
  const LuzesSemaforo({super.key, this.tamanho = 12});

  final double tamanho;

  @override
  Widget build(BuildContext context) {
    Widget luz(Color cor) => Container(
          width: tamanho,
          height: tamanho,
          margin: EdgeInsets.only(right: tamanho / 3),
          decoration: BoxDecoration(color: cor, shape: BoxShape.circle),
        );
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        luz(AppColors.vermelho),
        luz(AppColors.amarelo),
        luz(AppColors.verde),
      ],
    );
  }
}
