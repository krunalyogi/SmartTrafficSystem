
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import numpy as np

class AnalyticsCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig, self.ax = plt.subplots(figsize=(width, height), dpi=dpi)
        super(AnalyticsCanvas, self).__init__(self.fig)
        self.setParent(parent)
        self.ax.set_title("Traffic Density (Last 10 Cycles)")
        self.ax.set_xlabel("Cycle")
        self.ax.set_ylabel("Vehicle Count")
        self.data = []

    def update_chart(self, new_count):
        self.data.append(new_count)
        if len(self.data) > 10:
            self.data.pop(0)
            
        self.ax.clear()
        self.ax.set_title("Traffic Density (Last 10 Cycles)")
        self.ax.set_xlabel("Cycle")
        self.ax.set_ylabel("Vehicle Count")
        self.ax.grid(True, linestyle='--', alpha=0.6)
        
        # Color based on intensity
        color = 'green' if new_count < 5 else 'orange' if new_count < 10 else 'red'
        self.ax.bar(range(len(self.data)), self.data, color=color)
        
        self.draw()
