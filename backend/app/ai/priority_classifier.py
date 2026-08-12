class ComplaintPriorityClassifier:
    def classify_priority(self, category: str, description: str, duplicate_count_in_zone: int = 0) -> dict:
        score = 0
        reasons = []
        
        # Category weighting
        cat_scores = {
            "Missed collection": 30,
            "Late truck": 15,
            "Garbage not collected completely": 20,
            "Wrong collection location": 25,
            "Damaged/missed service": 20,
            "Driver issue": 35,
            "Other": 10
        }
        
        score += cat_scores.get(category, 15)
        
        # Description triggers (critical terms)
        critical_terms = ["hazard", "overflowing", "smell", "rotten", "rats", "blocking road", "emergency"]
        description_lower = description.lower() if description else ""
        matched_terms = [t for t in critical_terms if t in description_lower]
        
        if matched_terms:
            score += 20
            reasons.append(f"Contain critical keyword(s): {', '.join(matched_terms)}")
            
        # Duplicate tickets in same zone (cluster issue)
        if duplicate_count_in_zone > 2:
            score += 30
            reasons.append(f"Area hotspot detected: {duplicate_count_in_zone} complaints in same zone")
        elif duplicate_count_in_zone > 0:
            score += 15
            reasons.append("Multiple reports for the same zone")
            
        # Determine priority label
        if score >= 70:
            priority = "Critical"
        elif score >= 50:
            priority = "High"
        elif score >= 30:
            priority = "Medium"
        else:
            priority = "Low"
            
        # Expose main reason
        if not reasons:
            reasons.append(f"Based on category default weight for '{category}'")
            
        return {
            "priority": priority,
            "score": score,
            "explanation": " + ".join(reasons)
        }

priority_classifier = ComplaintPriorityClassifier()
