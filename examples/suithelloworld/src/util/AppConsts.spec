#! Package suithelloworld:util
#! Shared constants for SuitHelloWorld.

Class is AppConsts{
	replace [String] is namespace: ['suithelloworld', 'util'];

	held String is APP_TITLE: 'Suit Hello World';
	held String is APP_ICON_PATH: 'resources/icons/app-icon.svg';
	held String is INITIAL_BUTTON_LABEL: 'You have Clicked me 0 times.';
}
