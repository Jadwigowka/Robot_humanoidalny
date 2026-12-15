# Rozszerzenia Robot Studio

Ten etap dodaje testowalne fundamenty dla kolejnych funkcji platformy.

## Osobowość i inicjowanie rozmowy
`ai/personality.py` udostępnia profile neutral, friendly, curious, formal i playful. Inicjowanie rozmowy jest domyślnie wyłączone, wymaga zgody użytkownika, co najmniej 5 minut bezczynności i respektuje ciszę nocną. Moduł udostępnia prompt profilu, który należy przekazać do systemowego promptu wybranego providera.

## Przerywanie wypowiedzi
`ai/voice_activity.py` zawiera prosty detektor energii PCM. Po wykryciu kilku kolejnych głośnych ramek ustawia sygnał przerwania. To fundament VAD, nie pełna obsługa audio-duplex: integracja z aktywnym mikrofonem i zatrzymywaniem konkretnego silnika TTS pozostaje osobnym zadaniem. Detektor nie rozpoznaje emocji.

## Plugin SDK
`desktop_app/plugin_sdk.py` definiuje host-side capability checks i EventBus. Usługi muszą być jawnie wstrzyknięte przez hosta. SDK nie przekazuje kluczy API ani surowych obiektów urządzeń. Sam moduł nie tworzy granicy bezpieczeństwa dla niezaufanego kodu; subprocess pluginów nadal działa z uprawnieniami konta użytkownika.

## Visual Programming
`desktop_app/visual_programming.py` waliduje ograniczony zestaw bloków i symuluje ich kolejność. Symulator nie wysyła poleceń do robota.

## Skill Learning
`desktop_app/skill_library.py` przechowuje nazwane demonstracje jako ograniczone, walidowane kroki. Na tym etapie umiejętności nie są wykonywane na sprzęcie ani automatycznie wyuczone przez model.

## Oceny pluginów
`desktop_app/plugin_reviews.py` przechowuje oceny lokalnie. Nie są publikowane ani synchronizowane z globalnym katalogiem Marketplace.

## Ograniczenia
Rozpoznawanie twarzy i emocji głosowych wymagają osobnych modeli, kalibracji oraz jawnych zgód. Nie są deklarowane jako gotowe przez same moduły fundamentowe. Diagnostyka fizycznych czujników wymaga implementacji protokołu telemetrii firmware.
\n\n## Ręczne przerwanie TTS\nPanel Głos udostępnia przycisk „Przerwij wypowiedź”, podłączony do \`POST /api/ai/tts/stop\`. Zatrzymanie nie czeka na blokadę syntezy, więc może działać podczas trwającego odtwarzania.\n