#include <WiFi.h>
#include <HTTPClient.h>
#include <TinyGPSPlus.h>


// WIFI
const char* ssid = "TON_WIFI";
const char* password = "TON_MOT_DE_PASSE";


// API Flask
String serverURL =
"http://192.168.1.XX:5000/gps";


// GPS
TinyGPSPlus gps;


// UART GPS
HardwareSerial GPSserial(2);


// Pins
#define GPS_RX 16
#define GPS_TX 17



void setup() {

  Serial.begin(115200);



  WiFi.begin(
    ssid,
    password
  );


  Serial.print(
    "Connexion WiFi"
  );


  while(
    WiFi.status()!=WL_CONNECTED
  ){

    delay(500);

    Serial.print(".");

  }


  Serial.println();

  Serial.println(
    "WiFi connecté"
  );


}



void loop() {


  while(
    GPSserial.available()
  ){

    gps.encode(
      GPSserial.read()
    );

  }



  if(
    gps.location.isUpdated()
  ){


    float latitude =
    gps.location.lat();


    float longitude =
    gps.location.lng();



    float speed =
    gps.speed.kmph();



    Serial.println(
      latitude
    );


    Serial.println(
      longitude
    );



    sendGPS(

      latitude,

      longitude,

      speed

    );


  }


  delay(5000);


}




void sendGPS(

float lat,

float lon,

float speed

){


 if(
 WiFi.status()
 ==
 WL_CONNECTED
 ){


 HTTPClient http;


 http.begin(
    serverURL
 );


 http.addHeader(
    "Content-Type",
    "application/json"
 );



 String json =

 "{";

 json += "\"latitude\":";
 json += String(lat,6);

 json += ",";


 json += "\"longitude\":";
 json += String(lon,6);


 json += ",";


 json += "\"speed\":";
 json += String(speed);


 json += "}";



 int response =

 http.POST(
    json
 );


 Serial.print(
 "HTTP : "
 );


 Serial.println(
 response
 );


 http.end();


 }

}