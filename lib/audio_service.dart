import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:just_audio/just_audio.dart';

/// Abstraction over the audio player backend for easy unit testing.
abstract class AudioBackend {
  Future<void> setAudioBytes(Uint8List bytes, String contentType);
  Future<void> play();
  Future<void> stop();
  Future<void> dispose();
}

String _extensionForContentType(String contentType) {
  switch (contentType.toLowerCase()) {
    case 'audio/mpeg':
    case 'audio/mp3':
      return 'mp3';
    case 'audio/ogg':
      return 'ogg';
    case 'audio/aac':
      return 'aac';
    case 'audio/mp4':
    case 'audio/m4a':
      return 'm4a';
    case 'audio/wav':
    case 'audio/x-wav':
    default:
      return 'wav';
  }
}

/// Default [AudioBackend] backed by `just_audio`'s [AudioPlayer].
///
/// Writes bytes to a short-lived temp file rather than using
/// `StreamAudioSource`'s localhost HTTP proxy, which can trigger `(0) Source
/// error` on Android when cleartext loopback traffic is blocked.
class JustAudioBackend implements AudioBackend {
  final AudioPlayer _player;
  File? _tempFile;

  JustAudioBackend({AudioPlayer? player}) : _player = player ?? AudioPlayer();

  Future<void> _deleteTempFile() async {
    final file = _tempFile;
    _tempFile = null;
    if (file != null) {
      try {
        if (await file.exists()) {
          await file.delete();
        }
      } catch (_) {
        // Best-effort cleanup.
      }
    }
  }

  @override
  Future<void> setAudioBytes(Uint8List bytes, String contentType) async {
    await _deleteTempFile();
    final ext = _extensionForContentType(contentType);
    final file = File(
      '${Directory.systemTemp.path}/vista_tts_${DateTime.now().microsecondsSinceEpoch}.$ext',
    );
    await file.writeAsBytes(bytes, flush: true);
    _tempFile = file;
    await _player.setFilePath(file.path);
  }

  @override
  Future<void> play() => _player.play();

  @override
  Future<void> stop() => _player.stop();

  @override
  Future<void> dispose() async {
    await _player.dispose();
    await _deleteTempFile();
  }
}

/// Fetches TTS audio from the VISTA backend and plays it with `just_audio`.
class AudioService {
  final http.Client _httpClient;
  final bool _ownsHttpClient;
  final AudioBackend _backend;
  final String baseUrl;

  AudioService({
    http.Client? httpClient,
    AudioBackend? backend,
    String? baseUrl,
  })  : _httpClient = httpClient ?? http.Client(),
        _ownsHttpClient = httpClient == null,
        _backend = backend ?? JustAudioBackend(),
        baseUrl = baseUrl ?? defaultBaseUrl();

  static const String _envBaseUrl = String.fromEnvironment('BACKEND_URL');

  static String defaultBaseUrl() {
    if (_envBaseUrl.isNotEmpty) {
      return _envBaseUrl;
    }
    if (!kIsWeb && Platform.isAndroid) {
      return 'http://10.0.2.2:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  /// Requests speech synthesis from `POST /api/text-to-speech` and plays it.
  Future<void> speakText(
    String text, {
    String? voice,
    String? style,
  }) async {
    final cleanedText = text.trim();
    if (cleanedText.isEmpty) {
      throw ArgumentError('Text must not be empty.');
    }

    final payload = <String, dynamic>{'text': cleanedText};
    if (voice != null && voice.trim().isNotEmpty) {
      payload['voice'] = voice.trim();
    }
    if (style != null && style.trim().isNotEmpty) {
      payload['style'] = style.trim();
    }

    final uri = Uri.parse('$baseUrl/api/text-to-speech');
    final response = await _httpClient.post(
      uri,
      headers: const {'Content-Type': 'application/json'},
      body: json.encode(payload),
    );

    if (response.statusCode != 200) {
      throw Exception(
        'Failed to synthesize speech: ${response.statusCode} ${response.body}',
      );
    }

    if (response.bodyBytes.isEmpty) {
      throw Exception('TTS endpoint returned empty audio.');
    }

    final rawContentType = response.headers['content-type'] ?? 'audio/wav';
    final contentType = rawContentType.split(';').first.trim();

    await playAudioBytes(
      response.bodyBytes,
      contentType: contentType.isEmpty ? 'audio/wav' : contentType,
    );
  }

  /// Stops any current playback, loads [bytes], and starts playing.
  Future<void> playAudioBytes(
    Uint8List bytes, {
    String contentType = 'audio/wav',
  }) async {
    if (bytes.isEmpty) {
      throw ArgumentError('Audio bytes must not be empty.');
    }

    await _backend.stop();
    await _backend.setAudioBytes(bytes, contentType);
    await _backend.play();
  }

  Future<void> stop() => _backend.stop();

  Future<void> dispose() async {
    await _backend.dispose();
    if (_ownsHttpClient) {
      _httpClient.close();
    }
  }
}
