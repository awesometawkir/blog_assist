import logging
import random

logger = logging.getLogger(__name__)

class BangladeshMarketScanner:
    """
    Simulates a 'Market Domination' scanner by generating high-intent 
    keyword permutations for the Bangladesh Tech Market.
    """
    
    def __init__(self):
        self.tech_topics = [
            "SD-WAN", "Cisco Router", "Mikrotik", "Data Center", 
            "Linux Server", "Windows Server", "VPN Setup", 
            "Fiber Internet", "ISP Failover", "UPS Battery",
            "Generator", "Kubernetes", "Django Hosting", "VPS",
            "Cloud Storage", "Cyber Security", "Penetration Testing",
            "CCTV Camera", "Biometric Attendance", "POS Software",
            "Accounting Software", "ERP Solution", "Mobile App Development",
            "SEO Service", "Digital Marketing", "Facebook Boosting"
        ]
        
        self.modifiers = [
            "Bangladesh", "Dhaka", "Price in BD", 
            "Import Duty Bangladesh", "BTRC License", 
            "ISP Comparison BD", "Load Shedding Solution",
            "Best Provider BD", "Cost in Dhaka", "Chittagong",
            "Sylhet", "Supplier BD", "Wholesale Price"
        ]
        
    def scan_opportunities(self):
        """
        Generates permuted keywords and assigns a 'Zero Competition' score.
        """
        opportunities = []
        
        for topic in self.tech_topics:
            for mod in self.modifiers:
                keyword = f"{topic} {mod}"
                
                # Simulate Volume (Realistically niche but high value)
                volume = random.randint(50, 500) 
                
                # Competition is virtually zero as per user's strategy
                competition = 1 
                
                opportunities.append({
                    'keyword': keyword,
                    'volume': volume,
                    'competition': competition
                })
                
        # Shuffle to mix them up
        random.shuffle(opportunities)
        return opportunities
