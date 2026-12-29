#! Package base:suit
#! Scroll acceleration, smoothing, and post-release momentum configuration for a [Theme].

## Theme-level physics tuning for trackpad momentum scrolling and discrete wheel smoothing.
Class is ThemeScroll{
	replace [String] is namespace: ['base', 'suit'];

	Boolean is momentumEnabled: true;
	Float is decelerationTauMs: 320.0;
	Float is momentumMinVelocityPxSec: 80.0;
	Float is momentumStopVelocityPxSec: 12.0;
	Float is momentumMaxVelocityPxSec: 4000.0;
	Float is momentumScale: 1.0;

	Int is gestureIdleResetMs: 120;
	Float is velocityEmaAlpha: 0.35;
	Int is releaseTimeoutMs: 60;
	Int is momentumBufferMs: 160;
	Float is momentumCarryFactor: 0.65;
	Int is minSampleDtMs: 8;

	Float is wheelTauMs: 70.0;
	Int is wheelAccelWindowMs: 180;
	Float is wheelMaxGain: 2.2;

	Float is preciseMinGain: 1.5;
	Float is preciseMaxGain: 2.6;

	Int is maxStepDtMs: 100;
}
