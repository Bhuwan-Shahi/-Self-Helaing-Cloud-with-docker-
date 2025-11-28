Revised Abstract:

This project presents the development and implementation of an AI-powered self-healing cloud system that autonomously detects, diagnoses, and recovers from infrastructure failures. The system combines unsupervised anomaly detection with Deep Q-Learning (DQL) to create an intelligent fault management framework that minimizes downtime and reduces operational costs.

Our key contribution is a multi-layered approach that integrates real-time monitoring, anomaly detection, and reinforcement learning-based recovery actions. The system employs a hybrid architecture combining Isolation Forest for initial anomaly detection, K-means clustering for pattern recognition, and Deep Q-Learning for optimal recovery action selection. This approach enables context-aware remediation strategies that adapt to different types of infrastructure failures.

The system was tested using both simulated fault scenarios and real-world cloud infrastructure metrics, focusing on common failure modes including resource exhaustion, performance degradation, and configuration errors. Our methodology encompassed comprehensive data collection, model development, and rigorous testing in a containerized environment.

Results demonstrate significant improvements in key metrics:
- Fault Detection Accuracy: 92%
- Mean Time to Recovery (MTTR): 2.8 seconds
- Operational Cost Reduction: 34%
- System Availability: 99.99%

The framework shows exceptional scalability in containerized environments, maintaining consistent performance across multiple nodes. This research contributes to the field of autonomous cloud management and provides a practical implementation path for organizations seeking to enhance their infrastructure resilience.
