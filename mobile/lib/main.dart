import 'package:flutter/material.dart';

import 'screens/home_screen.dart';
import 'theme.dart';

void main() {
  runApp(const SemaforosApp());
}

class SemaforosApp extends StatelessWidget {
  const SemaforosApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Semáforos Recife',
      debugShowCheckedModeBanner: false,
      theme: criarTema(),
      home: const HomeScreen(),
    );
  }
}
