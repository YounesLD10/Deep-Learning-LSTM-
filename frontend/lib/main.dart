import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:provider/provider.dart';
import 'core/theme/app_theme.dart';
import 'core/routes/app_router.dart';
import 'features/auth/providers/auth_provider.dart';
import 'features/dashboard/providers/assets_provider.dart';
import 'features/prediction/providers/prediction_provider.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  
  // Initialize Firebase
  // TODO: Replace with your Firebase configuration
  // Get these values from Firebase Console > Project Settings > General
  await Firebase.initializeApp(
    options: const FirebaseOptions(
      apiKey: "AIzaSyDuRiBSpElOtBU8qAh8EbvzIO63Z-sp6M8", // Replace with your Firebase API Key
      appId: "1:1050125599804:web:de80e6206fec9b49c5ef39", // Replace with your Firebase App ID
      messagingSenderId: "1050125599804", // Replace with your Sender ID
      projectId: "dl-project-e78ba", // Replace with your Project ID
      authDomain: "dl-project-e78ba.firebaseapp.com", // Replace with your Auth Domain (e.g., project.firebaseapp.com)
    ),
  );
  
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AuthProvider()),
        ChangeNotifierProvider(create: (_) => AssetsProvider()),
        ChangeNotifierProvider(create: (_) => PredictionProvider()),
      ],
      child: MaterialApp.router(
        title: 'Ollex Crypto & Banking',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.darkTheme,
        routerConfig: AppRouter.router,
      ),
    );
  }
}





