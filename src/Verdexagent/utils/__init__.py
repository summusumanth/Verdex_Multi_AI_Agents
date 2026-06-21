"""Utility helpers actually used by the Verdex app.

Only the YOLO label lookup is needed at runtime; the old training/zip/yaml/image
helpers were removed along with the training pipeline.
"""

from dotenv import load_dotenv

load_dotenv()


labels = [
    'Zingiber officinale -ginger-', 'almonds', 'aloe vera', 'apple fruit', 'apricot', 'areca nut', 'ashwagandha', 'avacado', 'bamboo', 'banana',
    'beetroot', 'bell pepper -capsicum-', 'bitter gourd', 'black pepper', 'blackberry fruit', 'blackgram', 'blueberry fruit', 'bottle gourd', 'brinjal', 'brocoli',
    'cabbage', 'cactus', 'cardamom', 'carrot', 'cashew', 'cassava', 'cauliflower', 'chamomile', 'cherry', 'chilli pepper', 'cinnamon', 'coconut', 'coffee beans', 'coriander', 'cotton', 'cucumber', 'date palm', 'dates', 'dragon fruit', 'figs -anjeer-',
    'garlic', 'grapes', 'green gram -mung bean-', 'groundnut-peanut-', 'guava', 'jaggery', 'jute', 'kidney bean', 'kiwi fruit', 'lavender plant',
    'lemon', 'lychee', 'maize', 'mango', 'mint herb', 'mushroom', 'muskmelon', 'mustard crop', 'oats', 'okra -ladyfinger-', 'onion',
    'orange', 'orchid orchidaceae', 'papaya', 'pea', 'peach', 'pear fruit', 'pineapple', 'pista -pistachio-', 'plum fruit', 'pomegranate',
    'pomelo', 'potato', 'pumpkin', 'radish', 'raspberry fruit', 'rice', 'rose', 'rosemary', 'rubber plant', 'safflower',
    'saffron', 'sesame', 'sorghum', 'soursop', 'soybean', 'spinach', 'starfruit -carambola-', 'strawberry', 'sugar apple', 'sugarcane',
    'sunflower', 'sweet potato', 'tea', 'tomato', 'tulip', 'turmeric', 'walnut', 'watermelon', 'wheat'
]


def get_label_by_index(index):
    if 0 <= index < len(labels):
        return labels[index]
    return "Unknown"
