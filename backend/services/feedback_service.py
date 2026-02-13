"""Feedback service for managing user feedback and analytics"""

from typing import List, Optional, Dict
from datetime import datetime, timedelta
import json
from collections import defaultdict

from backend.models.feedback import FeedbackEntry, FeedbackStats, MessageMetadata
from backend.database import (
    store_feedback_entry,
    store_message_metadata,
    get_message_metadata,
    check_feedback_exists,
    get_connection
)
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)


class FeedbackService:
    """Service for handling feedback operations and analytics"""
    
    def __init__(self):
        pass
    
    def save_message_metadata(self, metadata: MessageMetadata) -> bool:
        """Store message metadata for future feedback correlation"""
        try:
            return store_message_metadata(metadata.to_dict())
        except Exception as e:
            logger.error(f"Error saving message metadata: {e}")
            return False
    
    def save_feedback(self, entry: FeedbackEntry) -> bool:
        """Store feedback entry in database"""
        try:
            return store_feedback_entry(entry.to_dict())
        except Exception as e:
            logger.error(f"Error saving feedback: {e}")
            return False
    
    def validate_feedback(self, chat_id: int, message_id: str) -> tuple[bool, Optional[str]]:
        """
        Validate feedback to prevent duplicates and spam
        Returns: (is_valid, error_message)
        """
        # Check if feedback already exists
        if check_feedback_exists(message_id, chat_id):
            return False, "Feedback already submitted for this message"
        
        # Check if message metadata exists
        metadata = get_message_metadata(message_id)
        if not metadata:
            return False, "Message not found"
        
        # Check if chat_id matches
        if metadata['chat_id'] != chat_id:
            return False, "Invalid chat ID"
        
        return True, None
    
    def get_feedback_stats(self, days: int = 7, agent: Optional[str] = None) -> FeedbackStats:
        """Calculate aggregated feedback statistics"""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            # Calculate date threshold
            date_threshold = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Base query
            base_query = "SELECT * FROM feedback_entries WHERE timestamp >= ?"
            params = [date_threshold]
            
            if agent:
                base_query += " AND agent_used = ?"
                params.append(agent)
            
            cursor.execute(base_query, params)
            rows = cursor.fetchall()
            
            # Calculate statistics
            total_feedback = len(rows)
            like_count = sum(1 for row in rows if row['rating'] == 'like')
            dislike_count = sum(1 for row in rows if row['rating'] == 'dislike')
            satisfaction_rate = like_count / total_feedback if total_feedback > 0 else 0.0
            
            # By agent breakdown
            by_agent = defaultdict(lambda: {'likes': 0, 'dislikes': 0})
            for row in rows:
                agent_name = row['agent_used']
                if row['rating'] == 'like':
                    by_agent[agent_name]['likes'] += 1
                else:
                    by_agent[agent_name]['dislikes'] += 1
            
            # Recent negative feedback
            recent_negative = []
            for row in rows:
                if row['rating'] == 'dislike':
                    recent_negative.append({
                        'query': row['query'][:100],  # Truncate for display
                        'comment': row['comment'] or 'No comment',
                        'agent': row['agent_used'],
                        'timestamp': row['timestamp']
                    })
            
            # Sort by timestamp and limit to 10
            recent_negative.sort(key=lambda x: x['timestamp'], reverse=True)
            recent_negative = recent_negative[:10]
            
            return FeedbackStats(
                total_feedback=total_feedback,
                like_count=like_count,
                dislike_count=dislike_count,
                satisfaction_rate=round(satisfaction_rate, 2),
                by_agent=dict(by_agent),
                recent_negative=recent_negative
            )
            
        except Exception as e:
            logger.error(f"Error calculating feedback stats: {e}")
            # Return empty stats on error
            return FeedbackStats(
                total_feedback=0,
                like_count=0,
                dislike_count=0,
                satisfaction_rate=0.0,
                by_agent={},
                recent_negative=[]
            )
        finally:
            conn.close()
    
    def get_recent_feedback(self, limit: int = 50) -> List[Dict]:
        """Retrieve recent feedback entries"""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM feedback_entries 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (limit,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"Error retrieving recent feedback: {e}")
            return []
        finally:
            conn.close()
    
    def get_feedback_by_agent(self, agent_type: str, days: int = 7) -> Dict:
        """Get feedback statistics for a specific agent"""
        stats = self.get_feedback_stats(days=days, agent=agent_type)
        
        agent_stats = stats.by_agent.get(agent_type, {'likes': 0, 'dislikes': 0})
        total = agent_stats['likes'] + agent_stats['dislikes']
        satisfaction = agent_stats['likes'] / total if total > 0 else 0.0
        
        return {
            'agent': agent_type,
            'total_feedback': total,
            'likes': agent_stats['likes'],
            'dislikes': agent_stats['dislikes'],
            'satisfaction_rate': round(satisfaction, 2)
        }
    
    def get_negative_feedback_patterns(self) -> List[Dict]:
        """
        Identify common failure patterns from negative feedback
        RLHF-inspired method for continuous improvement
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT comment, COUNT(*) as count 
                FROM feedback_entries 
                WHERE rating = 'dislike' AND comment IS NOT NULL
                GROUP BY comment 
                ORDER BY count DESC 
                LIMIT 10
            """)
            
            rows = cursor.fetchall()
            return [{'pattern': row['comment'], 'count': row['count']} for row in rows]
            
        except Exception as e:
            logger.error(f"Error analyzing feedback patterns: {e}")
            return []
        finally:
            conn.close()
    
    def get_improvement_suggestions(self) -> List[str]:
        """Generate actionable improvement suggestions based on feedback"""
        patterns = self.get_negative_feedback_patterns()
        suggestions = []
        
        for pattern in patterns[:5]:  # Top 5 patterns
            if pattern['count'] >= 3:  # Only if pattern appears multiple times
                suggestions.append(
                    f"Address '{pattern['pattern']}' issue ({pattern['count']} occurrences)"
                )
        
        return suggestions
    
    def export_for_training(self, rating: Optional[str] = None) -> List[Dict]:
        """
        Export feedback data in format compatible with RLHF training
        Prepares trajectories for future fine-tuning
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            query = "SELECT * FROM feedback_entries"
            params = []
            
            if rating:
                query += " WHERE rating = ?"
                params.append(rating)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Format for training (similar to your RL project's ART format)
            training_data = []
            for row in rows:
                training_data.append({
                    'question': row['query'],
                    'answer': row['answer'],
                    'rating': 5.0 if row['rating'] == 'like' else 1.0,  # Convert to 1-5 scale
                    'comment': row['comment'] or '',
                    'correct_answer': None,  # Can be filled manually
                    'timestamp': row['timestamp']
                })
            
            return training_data
            
        except Exception as e:
            logger.error(f"Error exporting feedback for training: {e}")
            return []
        finally:
            conn.close()
