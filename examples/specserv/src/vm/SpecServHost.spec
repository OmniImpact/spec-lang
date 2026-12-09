#! Package specserv:vm
#! Interface contract implemented by the SpecServ TUI frame to receive state and log change notifications.

Interface is SpecServHost{
	replace [String] is namespace: ['specserv', 'vm'];

	## Notifies the host that site configuration or server running state changed.
	Function is onChanged();

	## Notifies the host that new log lines or resource stats arrived.
	Function is onLogsChanged();
}

Class of SpecServHost is NoOpSpecServHost{
	replace [String] is namespace: ['specserv', 'vm'];

	replace Function is onChanged(){}
	replace Function is onLogsChanged(){}
}
