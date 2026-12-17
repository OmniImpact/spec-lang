#! Package cleoweather:coordinator:interfaces
#! Outbound port for async NWS forecast HTTP requests.

## Port interface for fetching raw NWS forecast responses asynchronously.
Interface is IWeatherClient{
	replace [String] is namespace: ['cleoweather', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'net', [HttpError, HttpResponse]],
		['base', 'sys', 'thread', [Task, ThreadScope]]
	];

	## Starts an async forecast request for [url] on [scope].
	##
	## @param scope: Active [ThreadScope] hosting the request task.
	## @param url: Forecast endpoint URL.
	## @return: Async [Task] yielding `Result[HttpResponse, HttpError]`.
	Function of Task of Result[HttpResponse, HttpError] is fetchForecast(ThreadScope is scope, String is url);
}
