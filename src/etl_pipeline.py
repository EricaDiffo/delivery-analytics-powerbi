"""
Pipeline ETL pour le projet Delivery Analytics
Extract - Transform - Load
"""

import pandas as pd
import sqlite3
from datetime import datetime
import os

print("Démarrage du pipeline ETL Delivery Analystics")
print("="*60)

print("\n ÉTAPE 1 : EXTRACTION DES DONNÉES")
print("-"*70)
print("Lecture des fichiers CSV...")

orders = pd.read_csv('data/orders.csv')
print("{len(orders)} commandes extraites")

deliveries = pd.read_csv('data/deliveries.csv')
print("{len(deliveries)} livraisons extraites")

drivers = pd.read_csv('data/drivers.csv')
print("{len(drivers)} livreurs extraits")


print("\n ÉTAPE 2 : TRANSFORMATION DES DONNÉES")
print("-"*70)

print("\n Transformation des commandes...")
orders['order_date'] = pd.to_datetime(orders['order_date'])

orders['year'] = orders['order_date'].dt.year
orders['month'] = orders['order_date'].dt.month
orders['month_name'] = orders['order_date'].dt.strftime('%B')
orders['day'] = orders['order_date'].dt.day
orders['day_name'] = orders['order_date'].dt.day_name()
orders['hour'] = orders['order_date'].dt.hour
orders['week'] = orders['order_date'].dt.isocalendar().week
orders['date_only'] = orders['order_date'].dt.date

def categorize_hour(hour):
    if 6 <= hour <= 12:
        return 'Matin'
    elif 12 <= hour <= 14:
        return 'Midi'
    elif 14 <= hour <= 18:
        return 'Après-midi'
    elif 18 <= hour <= 22:
        return 'Soirée'
    else:
        return 'Nuit'

orders['time_period'] = orders['hour'].apply(categorize_hour)
print("Dates converties")
print("{orders['month_name'].nunique()} mois différents")
print("{orders['day_name'].nunique()} jours de la semaine")


print("\n Transformation des Livraisons...")

deliveries['assigned_time'] = pd.to_datetime(deliveries['assigned_time'])
deliveries['pickup_time'] = pd.to_datetime(deliveries['pickup_time'])
deliveries['delivery_time'] = pd.to_datetime(deliveries['delivery_time'])

# Calculer la durée de livraison (en minutes)
deliveries['delivery_duration_min'] = (
    (deliveries['delivery_time'] - deliveries['pickup_time']).dt.total_seconds() / 60
)

# Calculer le temps d'attente avant pickup
deliveries['wait_time_min'] = (
    (deliveries['pickup_time'] - deliveries['assigned_time']).dt.total_seconds() / 60
)

# S'assurer que is_late est bien un booléen
deliveries['is_late'] = deliveries['is_late'].fillna(False).astype(bool)

# Calculer l'écart entre temps estimé et réel
deliveries['time_diff'] = deliveries['actual_time'] - deliveries['estimated_time']

print("{deliveries['is_late'].sum()} livraisons en retard")

print("\n🔄 Enrichissement des livreurs...")
# Convertir la date d'embauche
drivers['join_date'] = pd.to_datetime(drivers['join_date'])

# Calculer l'ancienneté en jours
drivers['seniority_days'] = (datetime.now() - drivers['join_date']).dt.days

# Calculer les stats par livreur depuis les livraisons
driver_stats = deliveries.groupby('driver_id').agg({
    'delivery_id': 'count',
    'delivery_duration_min' : 'mean',
    'is_late' : 'sum',
    'distance_km': 'sum'
}).reset_index()

driver_stats.columns = ['driver_id', 'nb_deliveries_period', 'avg_time',
                        'nb_late', 'total_distance']

# Joindre avec les infos livreurs
drivers = drivers.merge(driver_stats, on='driver_id', how='left')

# Remplir les NaN pour les livreurs sans livraisons
drivers[['nb_deliveries_period', 'avg_time', 'nb_late', 'total_distance']] = \
    drivers[['nb_deliveries_period', 'avg_time', 'nb_late', 'total_distance']].fillna(0)

#calculer le taux de retard
drivers['late_rate'] = (drivers['nb_late'] / drivers['nb_deliveries_period'] * 100).fillna(0).round(1)

print("   ✅ Statistiques par livreur calculées")
print("   ✅ Ancienneté calculée")

#calculer les KPIs globaux
print("\n🔄 Calcul des KPIs globaux...")

total_deliveries = len(deliveries)
successful_deliveries = len(deliveries[deliveries['delivery_status'] == 'delivered'])
success_rate = (successful_deliveries / total_deliveries * 100) if total_deliveries > 0 else 0

delivered = deliveries[deliveries['delivery_status'] == 'delivered']
avg_delivery_time = delivered['delivery_duration_min'].mean() if len(delivered) > 0 else 0
total_revenue = orders['total_amount'].sum()
total_distance = deliveries['distance_km'].sum()

print("   📈 Taux de réussite : {success_rate:.1f}%")
print("   ⏱️  Temps moyen : {avg_delivery_time:.1f} min")
print("   💰 CA total : {total_revenue:.2f}€")
print("   📏 Distance totale : {total_distance:.1f} km")

# ==================== LOAD (Chargement) ====================
print("\n💾 ÉTAPE 3 : CHARGEMENT DES DONNÉES")
print("-"*70)

print("\n🗄️  Chargement dans SQLite...")

#créer le dossier data s'il n'existe pas
os.makedirs('data', exist_ok=True)

#connexion à la base de données
db_path = 'data/delivery_database.db'
conn = sqlite3.connect(db_path)

try:
    #charger les tables
    orders.to_sql('orders', conn, if_exists='replace', index=False)
    print("   ✅ Table 'orders' : {len(orders)} lignes")
    deliveries.to_sql('deliveries', conn, if_exists='replace', index=False)
    print("   ✅ Table 'deliveries' : {len(deliveries)} lignes")
    drivers.to_sql('drivers', conn, if_exists='replace', index=False)
    print("   ✅ Table 'drivers' : {len(drivers)} lignes")
    print("\n   📁 Base de données créée : {db_path}")
    print("\n   📊 Structure de la base de données :")
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
        count = cursor.fetchone()[0]
        print("      • {table[0]} : {count} lignes")

except Exception as e:
    print("   ❌ Erreur lors du chargement : {e}")
    raise
finally:
    conn.close()

print("\n🔄 Export vers Excel...")
excel_path = 'data/delivery_data.xlsx'
try:
    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        orders.to_excel(writer, sheet_name='Orders', index=False)
        deliveries.to_excel(writer, sheet_name='Deliveries', index=False)
        drivers.to_excel(writer, sheet_name='Drivers', index=False)
    print("   ✅ Fichier Excel créé : {excel_path}")
    print("      • Feuille 'Orders' : {len(orders)} lignes")
    print("      • Feuille 'Deliveries' : {len(deliveries)} lignes")
    print("      • Feuille 'Drivers' : {len(drivers)} lignes")
    
except Exception as e:
    print("   ❌ Erreur lors de l'export Excel : {e}")
    raise

# ==================== VALIDATION ====================
print("\n✅ ÉTAPE 4 : VALIDATION")
print("-"*70)

print("\n🔍 Vérification de la qualité des données...")

# Vérifier les valeurs manquantes critiques
missing_orders = orders[['order_id', 'order_date', 'delivery_zone']].isnull().sum()
missing_deliveries = deliveries[['delivery_id', 'order_id', 'driver_id']].isnull().sum()

if missing_orders.sum() == 0 and missing_deliveries.sum() == 0:
    print("   ✅ Aucune valeur manquante dans les champs critiques")
else:
    print("   ⚠️  Valeurs manquantes détectées")

# ==================== RÉSUMÉ FINAL ====================
print("\n" + "="*70)
print("🎉 PIPELINE ETL TERMINÉ AVEC SUCCÈS !")
print("="*70)

print("\n📊 Fichiers générés :")
print("   ✅ data/delivery_database.db (SQLite)")
print("   ✅ data/delivery_data.xlsx (Excel)")

print("\n📈 Statistiques finales :")
print("   • Commandes : {len(orders)}")
print("   • Livraisons : {len(deliveries)}")
print("   • Livreurs : {len(drivers)}")
print("   • Zones : {orders['delivery_zone'].nunique()}")