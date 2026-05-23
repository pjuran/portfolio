import pandas as pd 
import matplotlib.pyplot as plt

plt.ion()

df = pd.read_csv('Titanic-Dataset.csv')

# print(df.columns)

# přidáme věkové skupiny
bins = [0, 12, 18, 35, 60, 80]
labels = ['dítě', 'teenager', 'mladý dospělý', 'dospělý', 'senior']
df['AgeGroup'] = pd.cut(df['Age'], bins=bins, labels=labels)

# vytvoření subplotů (3 řádky, 1 sloupec)
fig, axes = plt.subplots(3, figsize=(14, 12))
fig.suptitle('Titanic – základní analýza dat', fontsize=16, fontweight='bold')

# Histogram věku
axes[0].hist(df['Age'].dropna(), bins=100, color='skyblue')
axes[0].set_title('Rozložení věku pasažérů')
axes[0].set_xlabel('Věk')
axes[0].set_ylabel('Počet lidí')

# Rozložení pohlaví
sex_counts = df['Sex'].value_counts()
axes[1].bar(sex_counts.index, sex_counts.values, color=['#1f77b4', '#ff7f0e'])
axes[1].set_title('Rozložení pohlaví')
axes[1].set_xlabel('Pohlaví')
axes[1].set_ylabel('Počet pasažérů')
for i, v in enumerate(sex_counts.values):
    axes[1].text(i, v + 5, str(v), ha='center', fontweight='bold')

# Přežití celkově
survived_counts = df['Survived'].value_counts()
axes[2].bar(['Zemřel', 'Přežil'], survived_counts.values, color=['red', 'green'])
axes[2].set_title('Přežití na Titanicu')
axes[2].set_xlabel('Stav')
axes[2].set_ylabel('Počet lidí')
for i, v in enumerate(survived_counts.values):
    axes[2].text(i, v + 5, str(v), ha='center', fontweight='bold')

# úprava rozložení
plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.show()


print(df.info())        # typy dat + kolik chybějících
print(df.describe())    # základní statistiky (jen číselné sloupce)
print(df['Sex'].value_counts())  # distribuce pohlaví

# přežití podle pohlaví
survival_by_sex = df.groupby('Sex')['Survived'].mean()

# přežití podle třídy
survival_by_class = df.groupby('Pclass')['Survived'].mean()

# přežití podle věku
survival_by_age = df.groupby('AgeGroup')['Survived'].mean()

# === SUBPLOTS ===
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle('Analýza přežití pasažérů na Titanicu', fontsize=16, fontweight='bold')

# Pohlaví
axes[0, 0].bar(survival_by_sex.index, survival_by_sex.values, color=['blue', 'pink'])
axes[0, 0].set_title('Pravděpodobnost přežití podle pohlaví')
axes[0, 0].set_ylabel('Pravděpodobnost přežití')
axes[0, 0].set_ylim(0, 1)

for i, v in enumerate(survival_by_sex.values):
    axes[0, 0].text(i, v + 0.03, f"{v:.2f}", ha='center', fontweight='bold')

# Třída
axes[0, 1].bar(survival_by_class.index.astype(str), survival_by_class.values, color='gray')
axes[0, 1].set_title('Pravděpodobnost přežití podle třídy')
axes[0, 1].set_xlabel('Třída')
axes[0, 1].set_ylabel('Pravděpodobnost přežití')
axes[0, 1].set_ylim(0, 1)

for i, v in enumerate(survival_by_class.values):
    axes[0, 1].text(i, v + 0.03, f"{v:.2f}", ha='center', fontweight='bold')

# Věková skupina
axes[1, 0].bar(survival_by_age.index.astype(str), survival_by_age.values, color='orange')
axes[1, 0].set_title('Pravděpodobnost přežití podle věku')
axes[1, 0].set_ylabel('Pravděpodobnost přežití')
axes[1, 0].set_ylim(0, 1)

for i, v in enumerate(survival_by_age.values):
    axes[1, 0].text(i, v + 0.03, f"{v:.2f}", ha='center', fontweight='bold')

# Scatter – cena lístku vs přežití
axes[1, 1].scatter(df['Fare'], df['Survived'], alpha=0.5, color='purple')
axes[1, 1].set_title('Přežití vs. cena lístku')
axes[1, 1].set_xlabel('Cena lístku')
axes[1, 1].set_ylabel('Přežil (1) / Zemřel (0)')
axes[1, 1].grid(alpha=0.3)

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.show()

# vytvoření věkových skupin
bins = [0, 12, 18, 35, 60, 80]
labels = ['dítě', 'teenager', 'mladý dospělý', 'dospělý', 'senior']
df['AgeGroup'] = pd.cut(df['Age'], bins=bins, labels=labels)

# pivot pro pravděpodobnost přežití
pivot_mean = df.pivot_table(values='Survived', index=['Sex', 'Pclass'], columns='AgeGroup', aggfunc='mean')

# pivot pro počty lidí
pivot_counts = df.pivot_table(values='Survived', index=['Sex', 'Pclass'], columns='AgeGroup', aggfunc='size', fill_value=0)

# vykreslení grafu přežití
ax = pivot_mean.plot(kind='bar', figsize=(10,6))
plt.title('Pravděpodobnost přežití podle pohlaví, třídy a věku')
plt.ylabel('Pravděpodobnost přežití')
plt.legend(title='Věková skupina')

# přidání počtu lidí jako text nad sloupce
for container, col in zip(ax.containers, pivot_mean.columns):
    counts = pivot_counts[col]
    for rect, count in zip(container, counts):
        height = rect.get_height()
        ax.text(
            rect.get_x() + rect.get_width()/2,
            height + 0.02,
            f"n={count}",
            ha='center',
            va='bottom',
            fontsize=8,
            rotation=90
        )

plt.tight_layout()
plt.show()


input("Stiskni Enter pro zavření grafů…")