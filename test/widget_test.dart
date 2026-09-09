import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vista/main.dart';

void main() {
  testWidgets('App mounts and shows camera screen', (WidgetTester tester) async {
    // Mock the camera platform channels to avoid MissingPluginException
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('plugins.flutter.io/camera'),
      (MethodCall methodCall) async {
        if (methodCall.method == 'availableCameras') {
          return <Map<String, dynamic>>[
            {
              'name': '0',
              'lensFacing': 'back',
              'sensorOrientation': 90,
            }
          ];
        } else if (methodCall.method == 'initialize') {
          return null; // Simulate successful initialization
        }
        return null;
      },
    );

    const camera = CameraDescription(
      name: '0',
      lensDirection: CameraLensDirection.back,
      sensorOrientation: 90,
    );

    // Build our app and trigger a frame.
    await tester.pumpWidget(const MyApp(camera: camera));

    // Verify that our app bar title exists
    expect(find.text('VISTA Camera'), findsOneWidget);
  });
}
