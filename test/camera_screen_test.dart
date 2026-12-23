import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

// ignore: depend_on_referenced_packages
import 'package:camera_platform_interface/camera_platform_interface.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:vista/audio_service.dart';
import 'package:vista/camera_screen.dart';

class _FakeCameraPlatform extends CameraPlatform {
  final _initializedController =
      StreamController<CameraInitializedEvent>.broadcast();
  final _errorController = StreamController<CameraErrorEvent>.broadcast();
  final _closingController = StreamController<CameraClosingEvent>.broadcast();
  final _orientationController =
      StreamController<DeviceOrientationChangedEvent>.broadcast();

  _FakeCameraPlatform();

  @override
  Future<List<CameraDescription>> availableCameras() async => const [
        CameraDescription(
          name: '0',
          lensDirection: CameraLensDirection.back,
          sensorOrientation: 90,
        ),
      ];

  @override
  Future<int> createCameraWithSettings(
    CameraDescription cameraDescription,
    MediaSettings? mediaSettings,
  ) async =>
      1;

  @override
  Future<void> initializeCamera(
    int cameraId, {
    ImageFormatGroup imageFormatGroup = ImageFormatGroup.unknown,
  }) async {
    _initializedController.add(
      CameraInitializedEvent(
        cameraId,
        640,
        480,
        ExposureMode.auto,
        true,
        FocusMode.auto,
        true,
      ),
    );
  }

  @override
  Stream<CameraInitializedEvent> onCameraInitialized(int cameraId) =>
      _initializedController.stream;

  @override
  Stream<CameraClosingEvent> onCameraClosing(int cameraId) =>
      _closingController.stream;

  @override
  Stream<CameraErrorEvent> onCameraError(int cameraId) =>
      _errorController.stream;

  @override
  Stream<DeviceOrientationChangedEvent> onDeviceOrientationChanged() =>
      _orientationController.stream;

  @override
  Future<XFile> takePicture(int cameraId) async => XFile.fromData(
        Uint8List.fromList(const [0xFF, 0xD8, 0xFF, 0xE0]),
        name: 'capture.jpg',
        mimeType: 'image/jpeg',
      );

  @override
  Future<void> dispose(int cameraId) async {
    await _initializedController.close();
  }

  @override
  Widget buildPreview(int cameraId) => const SizedBox(key: Key('preview'));
}

class _FakeAudioBackend implements AudioBackend {
  final List<String> calls = [];
  Uint8List? lastBytes;
  String? lastContentType;

  @override
  Future<void> setAudioBytes(Uint8List bytes, String contentType) async {
    calls.add('setAudioBytes');
    lastBytes = bytes;
    lastContentType = contentType;
  }

  @override
  Future<void> play() async {
    calls.add('play');
  }

  @override
  Future<void> stop() async {
    calls.add('stop');
  }

  @override
  Future<void> dispose() async {
    calls.add('dispose');
  }
}

void main() {
  late CameraPlatform originalPlatform;

  const testCamera = CameraDescription(
    name: '0',
    lensDirection: CameraLensDirection.back,
    sensorOrientation: 90,
  );

  setUp(() {
    originalPlatform = CameraPlatform.instance;
    CameraPlatform.instance = _FakeCameraPlatform();
  });

  tearDown(() {
    CameraPlatform.instance = originalPlatform;
  });

  testWidgets('capture analyzes image and speaks the description',
      (WidgetTester tester) async {
    final audioBackend = _FakeAudioBackend();
    final wavBytes = Uint8List.fromList([82, 73, 70, 70, 9, 8, 7]);
    final requestedUrls = <String>[];
    String? ttsTextSent;

    final mockClient = MockClient.streaming((request, bodyStream) async {
      requestedUrls.add(request.url.toString());
      final bodyBytes = await bodyStream.toBytes();

      if (request.url.path == '/api/analyze') {
        final payload = json.encode({
          'description': 'Caution: chair on your left.',
          'priority': 0.72,
          'objects': [],
          'text_detected': [],
          'scene_uncertainty': false,
        });
        return http.StreamedResponse(
          Stream.value(utf8.encode(payload)),
          200,
          headers: {'content-type': 'application/json'},
        );
      }

      if (request.url.path == '/api/text-to-speech') {
        final body =
            json.decode(utf8.decode(bodyBytes)) as Map<String, dynamic>;
        ttsTextSent = body['text'] as String?;
        return http.StreamedResponse(
          Stream.value(wavBytes),
          200,
          headers: {'content-type': 'audio/wav'},
        );
      }

      return http.StreamedResponse(const Stream.empty(), 404);
    });

    final audioService = AudioService(
      httpClient: mockClient,
      backend: audioBackend,
      baseUrl: 'http://test.local:8000',
    );

    await tester.pumpWidget(
      MaterialApp(
        home: CameraScreen(
          camera: testCamera,
          audioService: audioService,
          httpClient: mockClient,
          baseUrl: 'http://test.local:8000',
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();

    expect(requestedUrls, [
      'http://test.local:8000/api/analyze',
      'http://test.local:8000/api/text-to-speech',
    ]);
    expect(ttsTextSent, 'Caution: chair on your left.');
    expect(
      find.text('Caution: chair on your left. (Priority: 0.72)'),
      findsOneWidget,
    );
    expect(audioBackend.calls, ['stop', 'setAudioBytes', 'play']);
    expect(audioBackend.lastBytes, wavBytes);
    expect(audioBackend.lastContentType, 'audio/wav');
  });

  testWidgets('keeps description visible when TTS fails',
      (WidgetTester tester) async {
    final audioBackend = _FakeAudioBackend();

    final mockClient = MockClient.streaming((request, bodyStream) async {
      await bodyStream.toBytes();
      if (request.url.path == '/api/analyze') {
        final payload = json.encode({
          'description': 'Door directly ahead.',
          'priority': 0.5,
        });
        return http.StreamedResponse(
          Stream.value(utf8.encode(payload)),
          200,
          headers: {'content-type': 'application/json'},
        );
      }
      return http.StreamedResponse(
        Stream.value(utf8.encode('TTS down')),
        502,
      );
    });

    final audioService = AudioService(
      httpClient: mockClient,
      backend: audioBackend,
      baseUrl: 'http://test.local:8000',
    );

    await tester.pumpWidget(
      MaterialApp(
        home: CameraScreen(
          camera: testCamera,
          audioService: audioService,
          httpClient: mockClient,
          baseUrl: 'http://test.local:8000',
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();

    expect(find.text('Door directly ahead. (Priority: 0.5)'), findsOneWidget);
    expect(find.textContaining('Audio playback failed'), findsOneWidget);
    expect(audioBackend.calls, isEmpty);
  });
}
