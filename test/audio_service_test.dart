import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:vista/audio_service.dart';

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
  test('playAudioBytes stops prior playback, loads bytes, and plays', () async {
    final backend = _FakeAudioBackend();
    final service = AudioService(
      backend: backend,
      baseUrl: 'http://localhost:8000',
    );
    final wav = Uint8List.fromList([82, 73, 70, 70]);

    await service.playAudioBytes(wav, contentType: 'audio/wav');

    expect(backend.calls, ['stop', 'setAudioBytes', 'play']);
    expect(backend.lastBytes, wav);
    expect(backend.lastContentType, 'audio/wav');
  });

  test('playAudioBytes rejects empty bytes', () async {
    final service = AudioService(
      backend: _FakeAudioBackend(),
      baseUrl: 'http://localhost:8000',
    );

    expect(
      () => service.playAudioBytes(Uint8List(0)),
      throwsArgumentError,
    );
  });

  test('speakText rejects blank text', () async {
    final service = AudioService(
      backend: _FakeAudioBackend(),
      baseUrl: 'http://localhost:8000',
    );

    expect(() => service.speakText('   '), throwsArgumentError);
  });

  test('speakText posts JSON to backend and plays returned audio', () async {
    final backend = _FakeAudioBackend();
    final wavBytes = Uint8List.fromList([82, 73, 70, 70, 1, 2, 3, 4]);
    late http.Request capturedRequest;

    final mockClient = MockClient((request) async {
      capturedRequest = request;
      return http.Response.bytes(
        wavBytes,
        200,
        headers: {'content-type': 'audio/wav; charset=binary'},
      );
    });

    final service = AudioService(
      httpClient: mockClient,
      backend: backend,
      baseUrl: 'http://10.0.2.2:8000',
    );

    await service.speakText(
      '  Chair on your left.  ',
      voice: 'Kore',
      style: 'calm',
    );

    expect(capturedRequest.method, 'POST');
    expect(
      capturedRequest.url.toString(),
      'http://10.0.2.2:8000/api/text-to-speech',
    );
    expect(
      json.decode(capturedRequest.body),
      {
        'text': 'Chair on your left.',
        'voice': 'Kore',
        'style': 'calm',
      },
    );
    expect(backend.calls, ['stop', 'setAudioBytes', 'play']);
    expect(backend.lastBytes, wavBytes);
    expect(backend.lastContentType, 'audio/wav');
  });

  test('speakText omits empty optional fields', () async {
    late Map<String, dynamic> sentBody;
    final mockClient = MockClient((request) async {
      sentBody = json.decode(request.body) as Map<String, dynamic>;
      return http.Response.bytes(
        Uint8List.fromList([1, 2, 3]),
        200,
        headers: {'content-type': 'audio/wav'},
      );
    });

    final service = AudioService(
      httpClient: mockClient,
      backend: _FakeAudioBackend(),
      baseUrl: 'http://localhost:8000',
    );

    await service.speakText('Hello.', voice: '  ');

    expect(sentBody, {'text': 'Hello.'});
  });

  test('speakText throws on non-200 status and empty audio', () async {
    final errorClient = MockClient(
      (_) async => http.Response('Server error', 502),
    );
    final errorService = AudioService(
      httpClient: errorClient,
      backend: _FakeAudioBackend(),
      baseUrl: 'http://localhost:8000',
    );
    await expectLater(
      errorService.speakText('Hello'),
      throwsA(isA<Exception>()),
    );

    final emptyClient = MockClient(
      (_) async => http.Response.bytes(Uint8List(0), 200),
    );
    final emptyService = AudioService(
      httpClient: emptyClient,
      backend: _FakeAudioBackend(),
      baseUrl: 'http://localhost:8000',
    );
    await expectLater(
      emptyService.speakText('Hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('stop and dispose delegate to backend', () async {
    final backend = _FakeAudioBackend();
    final service = AudioService(
      backend: backend,
      baseUrl: 'http://localhost:8000',
    );

    await service.stop();
    await service.dispose();

    expect(backend.calls, ['stop', 'dispose']);
  });
}
