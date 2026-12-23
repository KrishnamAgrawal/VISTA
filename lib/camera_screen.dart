import 'dart:convert';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

import 'audio_service.dart';

class CameraScreen extends StatefulWidget {
  final CameraDescription camera;
  final AudioService? audioService;
  final http.Client? httpClient;
  final String? baseUrl;

  const CameraScreen({
    super.key,
    required this.camera,
    this.audioService,
    this.httpClient,
    this.baseUrl,
  });

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  late CameraController _controller;
  late Future<void> _initializeControllerFuture;
  late AudioService _audioService;
  late bool _ownsAudioService;
  late http.Client _httpClient;
  late bool _ownsHttpClient;
  late String _baseUrl;

  bool _isUploading = false;
  bool _isSpeaking = false;
  String? _analysisResult;

  @override
  void initState() {
    super.initState();
    _baseUrl = widget.baseUrl ?? AudioService.defaultBaseUrl();
    _ownsAudioService = widget.audioService == null;
    _audioService = widget.audioService ?? AudioService(baseUrl: _baseUrl);
    _ownsHttpClient = widget.httpClient == null;
    _httpClient = widget.httpClient ?? http.Client();

    _controller = CameraController(
      widget.camera,
      ResolutionPreset.medium,
    );
    _initializeControllerFuture = _controller.initialize();
  }

  @override
  void dispose() {
    _controller.dispose();
    if (_ownsAudioService) {
      _audioService.dispose();
    }
    if (_ownsHttpClient) {
      _httpClient.close();
    }
    super.dispose();
  }

  Future<void> _takePicture() async {
    try {
      await _initializeControllerFuture;
      final image = await _controller.takePicture();

      if (!mounted) return;

      setState(() {
        _isUploading = true;
        _isSpeaking = false;
        _analysisResult = null;
      });

      final backendUrl = '$_baseUrl/api/analyze';
      final imageBytes = await image.readAsBytes();
      final request = http.MultipartRequest('POST', Uri.parse(backendUrl));
      request.files.add(
        http.MultipartFile.fromBytes(
          'file',
          imageBytes,
          filename: image.name.isNotEmpty ? image.name : 'capture.jpg',
        ),
      );

      final streamedResponse = await _httpClient.send(request);
      final responseData = await streamedResponse.stream.bytesToString();

      if (!mounted) return;

      if (streamedResponse.statusCode != 200) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Failed to analyze image: ${streamedResponse.statusCode}',
            ),
          ),
        );
        return;
      }

      final decoded = json.decode(responseData) as Map<String, dynamic>;
      final description = (decoded['description'] ?? '').toString().trim();
      final priority = decoded['priority'];

      setState(() {
        _analysisResult = '$description (Priority: $priority)';
      });

      if (description.isNotEmpty) {
        setState(() {
          _isSpeaking = true;
        });
        try {
          await _audioService.speakText(description);
        } catch (audioError) {
          if (!mounted) return;
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Audio playback failed: $audioError')),
          );
          debugPrint('Audio playback error: $audioError');
        }
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error: $e')),
      );
      debugPrint('Error: $e');
    } finally {
      if (mounted) {
        setState(() {
          _isUploading = false;
          _isSpeaking = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('VISTA Camera')),
      body: Stack(
        children: [
          FutureBuilder<void>(
            future: _initializeControllerFuture,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.done) {
                return SizedBox(
                  width: double.infinity,
                  height: double.infinity,
                  child: CameraPreview(_controller),
                );
              } else {
                return const Center(child: CircularProgressIndicator());
              }
            },
          ),
          if (_isUploading && !_isSpeaking)
            const Center(
              child: CircularProgressIndicator(),
            ),
          if (_analysisResult != null)
            Positioned(
              bottom: 112,
              left: 20,
              right: 20,
              child: Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Colors.black87,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      _analysisResult!,
                      style: const TextStyle(color: Colors.white, fontSize: 16),
                      textAlign: TextAlign.center,
                    ),
                    if (_isSpeaking) ...[
                      const SizedBox(height: 8),
                      const Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.volume_up, color: Colors.white70, size: 18),
                          SizedBox(width: 6),
                          Text(
                            'Speaking...',
                            style: TextStyle(color: Colors.white70, fontSize: 13),
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _isUploading ? null : _takePicture,
        child: const Icon(Icons.camera_alt),
      ),
      floatingActionButtonLocation: FloatingActionButtonLocation.centerFloat,
    );
  }
}
