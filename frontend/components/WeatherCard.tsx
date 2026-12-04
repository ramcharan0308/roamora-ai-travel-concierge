import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Cloud, CloudRain, Droplets, Sun, Wind, AlertCircle } from "lucide-react";
import type { WeatherData, WeatherDailyDay } from "@/types/roamora";

interface LegacyOpenMeteoWeather {
  current?: {
    temperature_2m?: number | null;
    wind_speed_10m?: number | null;
    precipitation?: number | null;
    weather_code?: number | null;
  };
  current_weather?: {
    temperature?: number | null;
    windspeed?: number | null;
    weathercode?: number | null;
  };
  current_units?: {
    temperature_2m?: string;
    wind_speed_10m?: string;
  };
  daily?:
    | {
        time?: string[];
        temperature_2m_max?: (number | null)[];
        temperature_2m_min?: (number | null)[];
        precipitation_probability_max?: (number | null)[];
      }
    | WeatherDailyDay[];
  normalized?: WeatherData;
  available?: boolean;
  within_forecast_horizon?: boolean;
  advisory_note?: string | null;
  error?: string | null;
}

export type WeatherCardInput = WeatherData | LegacyOpenMeteoWeather | null | undefined;

function describeWeatherCode(code?: number | null): string {
  if (code === null || code === undefined) return "Current Conditions";
  if (code === 0) return "Clear Sky";
  if (code <= 3) return "Partly Cloudy";
  if (code <= 48) return "Foggy";
  if (code <= 67) return "Rain";
  if (code <= 77) return "Snow";
  if (code <= 82) return "Rain Showers";
  return "Thunderstorm";
}

export function WeatherCard({ weather }: { weather: WeatherCardInput }) {
  if (!weather) {
    return (
      <Card className="bg-slate-100 text-slate-700 border border-slate-200">
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-base font-medium">
            <AlertCircle className="w-4 h-4 text-slate-500" /> Weather Unavailable
          </CardTitle>
        </CardHeader>
        <CardContent className="text-xs text-slate-600">
          Live weather data could not be retrieved for this destination.
        </CardContent>
      </Card>
    );
  }

  const normalized = "normalized" in weather && weather.normalized ? weather.normalized : null;
  const source: WeatherData | LegacyOpenMeteoWeather = normalized ?? weather;

  if ("available" in source && source.available === false) {
    return (
      <Card className="bg-slate-100 text-slate-700 border border-slate-200">
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-base font-medium">
            <AlertCircle className="w-4 h-4 text-slate-500" /> Weather Unavailable
          </CardTitle>
        </CardHeader>
        <CardContent className="text-xs text-slate-600">
          {source.advisory_note || source.error || "Forecast data is currently unavailable."}
        </CardContent>
      </Card>
    );
  }

  const legacy = source as LegacyOpenMeteoWeather;
  const temp = source.current?.temperature_2m ?? legacy.current_weather?.temperature ?? null;
  const wind = source.current?.wind_speed_10m ?? legacy.current_weather?.windspeed ?? null;
  const wcode = source.current?.weather_code ?? legacy.current_weather?.weathercode ?? null;
  const tempUnit =
    (source as WeatherData).current?.temperature_unit ?? legacy.current_units?.temperature_2m ?? "°C";
  const windUnit =
    (source as WeatherData).current?.wind_speed_unit ?? legacy.current_units?.wind_speed_10m ?? "km/h";

  let todayMax: number | null | undefined = null;
  let todayMin: number | null | undefined = null;
  let rainProb: number | null | undefined = null;

  if (Array.isArray(source.daily)) {
    todayMax = source.daily[0]?.temperature_2m_max;
    todayMin = source.daily[0]?.temperature_2m_min;
    rainProb = source.daily[0]?.precipitation_probability_max;
  } else if (source.daily) {
    todayMax = source.daily.temperature_2m_max?.[0];
    todayMin = source.daily.temperature_2m_min?.[0];
    rainProb = source.daily.precipitation_probability_max?.[0];
  }

  if (temp === null && todayMax === null) {
    return null;
  }

  const WeatherIcon = wcode !== null && wcode >= 51 ? CloudRain : wcode === 0 ? Sun : Cloud;

  return (
    <Card className="bg-gradient-to-br from-blue-500 to-blue-600 text-white border-none shadow-lg">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center justify-between text-lg font-medium">
          <span className="flex items-center gap-2">
            <WeatherIcon className="w-5 h-5" /> {describeWeatherCode(wcode)}
          </span>
          {rainProb !== null && rainProb !== undefined && (
            <span className="text-xs bg-white/20 px-2 py-0.5 rounded-full flex items-center gap-1">
              <Droplets className="w-3 h-3" /> {rainProb}% rain
            </span>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-end justify-between">
          <div>
            <div className="text-4xl font-bold">
              {temp !== null ? `${temp}${tempUnit}` : "--"}
            </div>
            <div className="text-blue-100 mt-1 flex items-center gap-2 text-sm">
              <Wind className="w-4 h-4" /> {wind !== null ? `${wind} ${windUnit}` : "--"}
            </div>
          </div>
          <div className="text-right">
            <div className="text-2xl font-semibold">
              {todayMax ?? "--"}° / {todayMin ?? "--"}°
            </div>
            <div className="text-blue-100 text-sm">Today</div>
          </div>
        </div>
        {"advisory_note" in source && source.advisory_note && (
          <p className="mt-3 text-xs text-blue-100 bg-white/10 rounded-md px-2.5 py-1.5">
            {source.advisory_note}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
