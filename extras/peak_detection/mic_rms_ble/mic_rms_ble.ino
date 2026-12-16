#include <ArduinoBLE.h>
#include <PDM.h>

BLEService sensorService("19B10000-E8F2-537E-4F6C-D104768A1214");
BLECharacteristic micChar("19B10001-E8F2-537E-4F6C-D104768A1214", BLENotify, 2);

short micBuffer[256];
volatile int micSamples = 0;
int16_t rmsValue = 0;

void onPDMdata() {
  int bytesAvail = PDM.available();
  PDM.read(micBuffer, bytesAvail);
  micSamples = bytesAvail / 2;
}

void setup() {
 Serial.begin(9600);
 PDM.onReceive(onPDMdata);
 PDM.begin(1, 16000);

    if (!BLE.begin()) { Serial.println("BLE failed"); while(1); }

    BLE.setLocalName("Nano33Sense");
    BLE.setAdvertisedService(sensorService);
    sensorService.addCharacteristic(micChar);
    BLE.addService(sensorService);
    BLE.advertise();
    Serial.println("BLE advertising...");
}

void loop() {
 BLEDevice central = BLE.central();
 if (central) {
   Serial.println("Connected: " + central.address());
   while (central.connected()) {
     // Mic RMS
     if (micSamples > 0) {
       long sum = 0;
       for (int i = 0; i < micSamples; i++) sum += (long)micBuffer[i] * micBuffer[i];
       rmsValue = (int16_t)sqrt(sum / micSamples);
       micChar.writeValue((byte*)&rmsValue, 2);
       micSamples = 0;
     }

         delay(50);
        }
        Serial.println("Disconnected");
    }
}
