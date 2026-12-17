#! Package cleoweather:util
#! Outbound HTTP adapter wrapping [base:net:Http] for NWS forecast requests.

## Implements [IWeatherClient] using [base:net:Http:get].
Class of IWeatherClient is NwsWeatherClient{
	replace [String] is namespace: ['cleoweather', 'util'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'net', [HttpError, HttpResponse, as Http()]],
		['base', 'sys', 'thread', [Task, ThreadScope]],
		['cleoweather', 'coordinator', 'interfaces', IWeatherClient]
	];

	## Starts an async HTTP GET request for [url] on [scope].
	##
	## @param scope: Active [ThreadScope] hosting the request task.
	## @param url: NWS gridpoint forecast URL.
	## @return: Async [Task] yielding `Result[HttpResponse, HttpError]`.
	replace Function of Task of Result[HttpResponse, HttpError] is fetchForecast(ThreadScope is scope, String is url){
		return get(scope: scope, url: url);
	}
}
