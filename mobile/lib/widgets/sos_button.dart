import 'package:flutter/material.dart';
import '../core/constants.dart';

class SosButton extends StatefulWidget {
  final VoidCallback onTrigger;
  final bool isTriggered;

  const SosButton({
    super.key,
    required this.onTrigger,
    required this.isTriggered,
  });

  @override
  State<SosButton> createState() => _SosButtonState();
}

class _SosButtonState extends State<SosButton> with SingleTickerProviderStateMixin {
  late AnimationController _pulseController;
  late Animation<double> _scaleAnimation;
  late Animation<double> _opacityAnimation;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 2),
    )..repeat();

    _scaleAnimation = Tween<double>(begin: 1.0, end: 1.5).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeOut),
    );

    _opacityAnimation = Tween<double>(begin: 0.6, end: 0.0).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeOut),
    );
  }

  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final activeColor = widget.isTriggered ? AppColors.riskCritical : AppColors.riskHigh;

    return GestureDetector(
      onLongPress: widget.onTrigger,
      child: Center(
        child: Stack(
          alignment: Alignment.center,
          children: [
            // Pulsating Background rings
            if (!widget.isTriggered)
              AnimatedBuilder(
                animation: _pulseController,
                builder: (context, child) {
                  return Container(
                    width: 140 * _scaleAnimation.value,
                    height: 140 * _scaleAnimation.value,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: AppColors.riskHigh.withOpacity(_opacityAnimation.value),
                    ),
                  );
                },
              ),

            // Inner solid glowing button
            Container(
              width: 130,
              height: 130,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                gradient: LinearGradient(
                  colors: [activeColor, activeColor.withRed(150)],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                boxShadow: [
                  BoxShadow(
                    color: activeColor.withOpacity(0.4),
                    blurRadius: 20,
                    spreadRadius: 3,
                  ),
                ],
              ),
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisSize.mainAxisAlignment,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(
                      Icons.warning_amber_rounded,
                      size: 40,
                      color: Colors.white,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      widget.isTriggered ? 'ACTIVE' : 'SOS',
                      style: const TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.w900,
                        letterSpacing: 2,
                        color: Colors.white,
                      ),
                    ),
                    if (!widget.isTriggered) ...[
                      const SizedBox(height: 2),
                      const Text(
                        'HOLD 3s',
                        style: TextStyle(
                          fontSize: 10,
                          fontWeight: FontWeight.bold,
                          color: Colors.white70,
                        ),
                      ),
                    ]
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
