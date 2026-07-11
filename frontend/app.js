/************************************************
 * Ride Rate IA - Frontend
 * app.js
 ************************************************/

/***************
 * CONFIGURATION
 ***************/
const API_URL = "http://127.0.0.1:5000";

// Lors du déploiement sur Render,
// remplacer par :
// const API_URL = "";


/*********************
 * VARIABLES GLOBALES
 *********************/
let map = null;
let vehicleMarker = null;
let revenueChart = null;


/*********************
 * INITIALISATION CARTE
 *********************/
function initMap() {

    const mapElement = document.getElementById("map");

    if (!mapElement) return;

    map = L.map("map").setView([-4.325, 15.322], 13);

    L.tileLayer(
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            maxZoom: 19,
            attribution: "&copy; OpenStreetMap"
        }
    ).addTo(map);

}


/*********************
 * MISE A JOUR GPS
 *********************/
function updateMap(gps){

    if(!map) return;

    if(
        gps.latitude === 0 ||
        gps.longitude === 0
    ){
        return;
    }

    const position = [

        gps.latitude,

        gps.longitude

    ];

    if(vehicleMarker){

        vehicleMarker.setLatLng(position);

    }

    else{

        vehicleMarker = L.marker(position)
        .addTo(map);

    }

    vehicleMarker.bindPopup(

        `
        <b>Véhicule IA</b><br>

        Vitesse :
        ${gps.speed} km/h

        <br>

        Distance :
        ${gps.distance_totale_km} km
        `

    );

    map.panTo(position);

}


/*********************
 * INITIALISATION
 * DU GRAPHIQUE
 *********************/
function initChart(){

    const canvas =
    document.getElementById(
        "revenueChart"
    );

    if(!canvas){

        return;

    }

    revenueChart = new Chart(

        canvas,

        {

            type:"line",

            data:{

                labels:[],

                datasets:[{

                    label:"Tarifs prédits",

                    data:[],

                    borderColor:"#0d9488",

                    backgroundColor:
                    "rgba(13,148,136,0.15)",

                    fill:true,

                    tension:0.4

                }]

            },

            options:{

                responsive:true,

                maintainAspectRatio:false,

                plugins:{

                    legend:{

                        display:true

                    }

                },

                scales:{

                    y:{

                        beginAtZero:false

                    }

                }

            }

        }

    );

}


/*********************
 * METTRE A JOUR
 * LE GRAPHIQUE
 *********************/
function updateChart(history){

    if(!revenueChart){

        return;

    }

    const labels=[];

    const data=[];

    history
    .slice()
    .reverse()
    .forEach(item=>{

        labels.push(

            item.heure+"h"

        );

        data.push(

            item.tarif

        );

    });

    revenueChart.data.labels = labels;

    revenueChart.data.datasets[0].data = data;

    revenueChart.update();

}
/*************************
 * PREDICTION IA
 *************************/
async function predictTarif() {

    try {

        const body = {

            heure: parseInt(document.getElementById("heure").value),

            jour_semaine: parseInt(document.getElementById("jour").value),

            trafic: parseInt(document.getElementById("trafic").value),

            demande: parseInt(document.getElementById("demande").value),

            distance: parseFloat(document.getElementById("distance").value),

            carburant: parseFloat(document.getElementById("carburant").value),

            prix_carburant: 2800,

            vitesse_moyenne: parseInt(document.getElementById("vitesse").value),

            meteo: document.getElementById("meteo").value,

            evenement: 0

        };

        const response = await fetch(API_URL + "/predict", {

            method: "POST",

            headers: {

                "Content-Type": "application/json"

            },

            body: JSON.stringify(body)

        });

        const result = await response.json();

        if (!response.ok) {

            alert(result.erreur);

            return;

        }

        document.getElementById("resultat").innerHTML =

            `<strong>Tarif prédit :</strong> ${result.tarif} FC`;

    }

    catch (error) {

        console.error(error);

        alert("Impossible de contacter le serveur.");

    }

}
/*************************
 * DASHBOARD
 *************************/
async function loadDashboard(){

    try{

        const response = await fetch(

            API_URL + "/dashboard"

        );

        const data = await response.json();

        const stats = document.getElementById("stats");

        if(stats){

            stats.innerHTML =

            `
            <div><b>Trajets</b><br>${data.kpis.trajets_totaux}</div>

            <div><b>Journalier</b><br>${data.kpis.revenu_journalier} FC</div>

            <div><b>Mensuel</b><br>${data.kpis.revenu_mensuel} FC</div>

            <div><b>Précision</b><br>${data.kpis.precision_modele}%</div>
            `;

        }

        updateMap(

            data.dernier_gps

        );

    }

    catch(error){

        console.error(error);

    }

}
/*************************
 * HISTORIQUE
 *************************/
async function loadHistory(){

    try{

        const response = await fetch(

            API_URL+"/history"

        );

        const history = await response.json();

        const table = document.getElementById(

            "historyTable"

        );

        if(table){

            table.innerHTML="";

            history.forEach(item=>{

                table.innerHTML +=

                `
                <tr>

                <td>${item.id}</td>

                <td>${item.heure}</td>

                <td>${item.trafic}</td>

                <td>${item.demande}</td>

                <td>${item.distance}</td>

                <td>${item.tarif}</td>

                </tr>

                `;

            });

        }

        updateChart(

            history

        );

    }

    catch(error){

        console.error(error);

    }

}
/*************************
 * GPS
 *************************/
async function loadGPS(){

    try{

        const response = await fetch(

            API_URL+"/gps"

        );

        const gps = await response.json();

        const element =

        document.getElementById(

            "gps"

        );

        if(element){

            element.innerHTML=

            `
            Latitude : ${gps.latitude}

            <br>

            Longitude : ${gps.longitude}

            <br>

            Vitesse : ${gps.speed} km/h

            <br>

            Distance :

            ${gps.distance_totale_km} km
            `;

        }

        updateMap(

            gps

        );

    }

    catch(error){

        console.error(error);

    }

}
