import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qr_flutter/qr_flutter.dart';
import '../core/constants.dart';
import '../core/utils.dart';
import '../providers/auth_provider.dart';
import '../widgets/glass_card.dart';
import '../data/models/models.dart';

class DigitalIdScreen extends ConsumerStatefulWidget {
  const DigitalIdScreen({super.key});

  @override
  ConsumerState<DigitalIdScreen> createState() => _DigitalIdScreenState();
}

class _DigitalIdScreenState extends ConsumerState<DigitalIdScreen> {
  bool _isLoading = false;
  DigitalID? _digitalId;
  
  // Creation state parameters
  String _selectedKyc = 'aadhaar';
  final _docNumberController = TextEditingController();
  DateTime _tripEnd = DateTime.now().add(const Duration(days: 7));

  @override
  void initState() {
    super.initState();
    _fetchDigitalId();
  }

  @override
  void dispose() {
    _docNumberController.dispose();
    super.dispose();
  }

  Future<void> _fetchDigitalId() async {
    setState(() => _isLoading = true);
    try {
      final api = ref.read(apiClientProvider);
      final auth = ref.read(authProvider);
      final userId = auth.profile?.id ?? ref.read(localStorageProvider).getUserId();

      if (userId != null) {
        final response = await api.get(ApiConstants.digitalIdOf(userId));
        setState(() {
          _digitalId = DigitalID.fromJson(response.data);
        });
      }
    } catch (e) {
      debugPrint('No active Digital ID: $e');
    } finally {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _generateId() async {
    if (_docNumberController.text.trim().isEmpty) {
      AppUtils.showSnackBar(context, 'Please enter document number', color: AppColors.riskHigh);
      return;
    }

    setState(() => _isLoading = true);
    try {
      final api = ref.read(apiClientProvider);
      final response = await api.post(
        ApiConstants.digitalId,
        data: {
          'kyc_type': _selectedKyc,
          'kyc_document_number': _docNumberController.text.trim(),
          'trip_start': DateTime.now().toUtc().toIso8601String(),
          'trip_end': _tripEnd.toUtc().toIso8601String(),
        },
      );

      setState(() {
        _digitalId = DigitalID.fromJson(response.data);
      });
      if (mounted) {
        AppUtils.showSnackBar(context, 'Digital ID issued successfully!', color: AppColors.riskLow);
      }
    } catch (e) {
      if (mounted) {
        AppUtils.showSnackBar(context, e.toString(), color: AppColors.riskHigh);
      }
    } finally {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return Scaffold(
        appBar: AppBar(title: const Text('DIGITAL ID')),
        body: const Center(child: CircularProgressIndicator(color: AppColors.accent)),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('DIGITAL ID'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_digitalId != null) ...[
              // QR Code Display
              Center(
                child: GlassCard(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    children: [
                      Container(
                        color: Colors.white,
                        padding: const EdgeInsets.all(12),
                        child: QrImageView(
                          data: _digitalId!.qrCodeData,
                          version: QrVersions.auto,
                          size: 200.0,
                        ),
                      ),
                      const SizedBox(height: 16),
                      Text(
                        'DID: ${AppUtils.truncateString(_digitalId!.didHash, 24)}',
                        style: TextStyle(
                          fontSize: 12,
                          fontFamily: 'monospace',
                          color: AppColors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 24),

              // ID Parameters details
              GlassCard(
                child: Column(
                  children: [
                    _buildRowDetail('KYC Type', _digitalId!.kycType.toUpperCase()),
                    const Divider(color: Color(0xFF334155), height: 16),
                    _buildRowDetail('Valid From', AppUtils.formatDate(_digitalId!.tripStart)),
                    const Divider(color: Color(0xFF334155), height: 16),
                    _buildRowDetail('Valid Until', AppUtils.formatDate(_digitalId!.tripEnd)),
                    const Divider(color: Color(0xFF334155), height: 16),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text('Blockchain Registry', style: TextStyle(color: AppColors.textSecondary)),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                          decoration: BoxDecoration(
                            color: AppColors.riskLow.withOpacity(0.15),
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: const Row(
                            children: [
                              Icon(Icons.check_circle_outline, color: AppColors.riskLow, size: 12),
                              SizedBox(width: 4),
                              Text(
                                'FABRIC AUDITED',
                                style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: AppColors.riskLow),
                              ),
                            ],
                          ),
                        )
                      ],
                    ),
                  ],
                ),
              ),
            ] else ...[
              // Setup/Request digital ID Form
              const Text(
                'Generate Digital Tourist ID',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold, fontFamily: 'Outfit'),
              ),
              const SizedBox(height: 8),
              const Text(
                'Provide valid credentials to receive a cryptographically audited digital ID valid for the duration of your trip.',
                style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
              ),
              const SizedBox(height: 30),

              // Dropdown
              DropdownButtonFormField<String>(
                value: _selectedKyc,
                decoration: const InputDecoration(labelText: 'KYC Document Type'),
                items: const [
                  DropdownMenuItem(value: 'aadhaar', child: Text('Aadhaar Card')),
                  DropdownMenuItem(value: 'passport', child: Text('Passport')),
                  DropdownMenuItem(value: 'driving_license', child: Text('Driving License')),
                ],
                onChanged: (val) => setState(() => _selectedKyc = val!),
              ),
              const SizedBox(height: 16),

              TextFormField(
                controller: _docNumberController,
                decoration: const InputDecoration(labelText: 'Document Number / ID Hash'),
              ),
              const SizedBox(height: 16),

              // Date Selector widget
              ListTile(
                title: const Text('Trip Validity (End Date)'),
                subtitle: Text(AppUtils.formatDate(_tripEnd)),
                trailing: const Icon(Icons.calendar_month_outlined, color: AppColors.primary),
                tileColor: AppColors.surface,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                onTap: () async {
                  final picked = await showDatePicker(
                    context: context,
                    initialDate: _tripEnd,
                    firstDate: DateTime.now(),
                    lastDate: DateTime.now().add(const Duration(days: 90)),
                  );
                  if (picked != null) {
                    setState(() {
                      _tripEnd = picked;
                    });
                  }
                },
              ),
              const SizedBox(height: 24),

              ElevatedButton(
                onPressed: _generateId,
                child: const Text('ISSUE DIGITAL TOURIST ID'),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildRowDetail(String label, String value) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: const TextStyle(color: AppColors.textSecondary)),
        Text(value, style: const TextStyle(fontWeight: FontWeight.bold)),
      ],
    );
  }
}
