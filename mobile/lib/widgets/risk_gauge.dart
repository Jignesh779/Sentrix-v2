import 'package:flutter/material.dart';
import '../core/constants.dart';

class RiskGauge extends StatelessWidget {
  final double score;
  final String level;

  const RiskGauge({
    super.key,
    required this.score,
    required this.level,
  });

  @override
  Widget build(BuildContext context) {
    Color gaugeColor;
    if (score < 25) {
      gaugeColor = AppColors.riskLow;
    } else if (score < 50) {
      gaugeColor = AppColors.riskModerate;
    } else if (score < 75) {
      gaugeColor = AppColors.riskHigh;
    } else {
      gaugeColor = AppColors.riskCritical;
    }

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Stack(
          alignment: Alignment.center,
          children: [
            // Outer glowing ring
            Container(
              width: 190,
              height: 190,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                boxShadow: [
                  BoxShadow(
                    color: gaugeColor.withOpacity(0.15),
                    blurRadius: 30,
                    spreadRadius: 5,
                  ),
                ],
              ),
            ),
            // Background track
            SizedBox(
              width: 170,
              height: 170,
              child: CircularProgressIndicator(
                value: 1.0,
                strokeWidth: 14,
                valueColor: AlwaysStoppedAnimation<Color>(Colors.white.withOpacity(0.05)),
              ),
            ),
            // Actual risk level progress value
            SizedBox(
              width: 170,
              height: 170,
              child: CircularProgressIndicator(
                value: score / 100,
                strokeWidth: 14,
                strokeCap: StrokeCap.round,
                valueColor: AlwaysStoppedAnimation<Color>(gaugeColor),
              ),
            ),
            // Center texts
            Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  score.toStringAsFixed(1),
                  style: TextStyle(
                    fontSize: 44,
                    fontWeight: FontWeight.w900,
                    color: AppColors.textPrimary,
                    fontFamily: 'Outfit',
                    shadows: [
                      Shadow(
                        color: Colors.black.withOpacity(0.3),
                        blurRadius: 4,
                        offset: const Offset(0, 2),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  'RISK SCORE',
                  style: TextStyle(
                    fontSize: 10,
                    letterSpacing: 2,
                    fontWeight: FontWeight.bold,
                    color: AppColors.textMuted,
                  ),
                ),
                const SizedBox(height: 4),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                  decoration: BoxDecoration(
                    color: gaugeColor.withOpacity(0.2),
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(color: gaugeColor, width: 1),
                  ),
                  child: Text(
                    level.toUpperCase(),
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 1.5,
                      color: gaugeColor,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ],
    );
  }
}
