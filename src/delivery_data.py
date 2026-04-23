"""
Script de génération de données pour le projet Delivery Analytics
Génère des données fictives de commandes, livreurs et livraisons
"""

import pandas as pd
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker('fr_FR')
random.seed(42)

print("Démarrage de la génération de données ...")

NB_COMMANDES = 2000
NB_LIVREURS = 50

# Listes pour les choix aléatoires
ZONES = ['Paris Centre', 'Paris Nord', 'Paris Sud', 'Paris Est', 'Paris Ouest']
CODES_POSTAUX = ['75001', '75002', '75011', '75015', '75018', '75020']
STATUTS = ['delivered', 'failed', 'cancelled', 'in_progress']
VEHICULES = ['bike', 'scooter', 'car']

print("\n Génération des livreurs ...")

livreurs = []

for i in range(NB_LIVREURS):
    livreur = {
        'driver_id': f'DRV-{i+1:04d}',
        'driver_name': fake.name(),
        'vehicle_type': random.choice(VEHICULES),
        'join_date': fake.date_between(start_date='-2y', end_date='-1m'),
        'rating': round(random.uniform(3.5, 5.0), 1),
        'total_deliveries': random.randint(50, 1000),
        'is_active': random.choice([True,True,True, False]),
    }
    livreurs.append(livreur)

# Convertir en DataFrame
df_livreurs = pd.DataFrame(livreurs)
print("{len(df_livreurs)} livreurs générés")


print("\n Génération des commandes ...")
commandes = []

for i in range(NB_COMMANDES):
    # Date de commande dans les 30 derniers jours
    order_date = fake.date_between(start_date='-30y', end_date='now')

    commande = {
        'order_id': f'ORD-{i+1:04d}',
        'customer_id': random.randint(1, 500),
        'order_date': order_date,
        'pickup_address': fake.street_address(),
        'delivery_address': fake.street_address(),
        'postal_code': random.choice(CODES_POSTAUX),
        'delivery_zone': random.choice(ZONES),
        'total_amount': round(random.uniform(15.0, 80.0), 2),
        'order_status': random.choices(
            STATUTS,
            weights=[0.82, 0.05, 0.0175, 0.1125]
        )[0]
    }
    commandes.append(commande)

df_commandes = pd.DataFrame(commandes)
print("{len(df_commandes)} commandes générées")


print("\n Génération des livraisons ...")
livraisons = []
for i, commande in enumerate(commandes):
    if commande['order_status'] == 'cancelled':
        continue

    livreurs_actifs = df_livreurs[df_livreurs['is_active'] == True]
    driver_id = random.choice(livreurs_actifs['driver_id'].tolist())

    order_date = commande['order_date']
    assigned_time = order_date + timedelta(minutes=random.randint(2, 10))
    pickup_time = assigned_time + timedelta(minutes=random.randint(5, 20))

    # Temps de livraison (varie selon zone)
    if 'Banlieue' in commande['delivery_zone']:
        temps_livraison = random.randint(30, 60)
    else:
        temps_livraison = random.randint(15, 45)

    distance_km = round(temps_livraison / 3 + random.uniform(-2, 2), 1)
    if distance_km < 1:
        distance_km = 1.5

    if commande['order_status'] == 'delivered':
        delivery_time = pickup_time + timedelta(minutes=temps_livraison)
        actual_time = temps_livraison
    else:
        delivery_time = None
        actual_time = None

    is_late = actual_time > 45 if actual_time else False

    livraison = {
        'delivery_id': f'DRV-{i+1:04d}',
        'order_id': commande['order_id'],
        'driver_id': driver_id,
        'assigned_time': assigned_time,
        'pickup_time': pickup_time,
        'delivery_time': delivery_time,
        'estimated_time': 30,
        'actual_time': actual_time,
        'distance_km': distance_km,
        'delivery_status': commande['order_status'],
        'is_late': is_late
    }
    livraisons.append(livraison)

df_livraisons = pd.DataFrame(livraisons)
print("{len(df_livraisons)} livraisons générées")


print("\n Sauvegarde des fichier CSV...")

import  os
os.makedirs('data', exist_ok=True)

df_commandes.to_csv('data/orders.csv', index=False, encoding='utf-8')
print("   ✅ data/orders.csv")

df_livraisons.to_csv('data/deliveries.csv', index=False, encoding='utf-8')
print("   ✅ data/deliveries.csv")

df_livreurs.to_csv('data/drivers.csv', index=False, encoding='utf-8')
print("   ✅ data/drivers.csv")

# ==================== RÉSUMÉ ====================
print("\n" + "="*60)
print("🎉 GÉNÉRATION TERMINÉE !")
print("="*60)
print("\n📊 Données générées :")
print("   • {len(df_commandes)} commandes")
print("   • {len(df_livraisons)} livraisons")
print("   • {len(df_livreurs)} livreurs")
print("\n💰 Montant total : {df_commandes['total_amount'].sum():.2f}€")
print("📏 Distance totale : {df_livraisons['distance_km'].sum():.1f} km")