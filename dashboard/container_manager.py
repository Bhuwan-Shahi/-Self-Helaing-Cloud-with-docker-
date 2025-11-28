#!/usr/bin/env python3
"""
Container Management Module
Handles container operations from the dashboard
"""

import docker
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class ContainerManager:
    """Manage Docker containers from the UI"""
    
    def __init__(self):
        self.client = docker.from_env()
    
    def list_containers(self, all_containers=True) -> List[Dict]:
        """List all containers"""
        try:
            containers = self.client.containers.list(all=all_containers)
            container_list = []
            
            for c in containers:
                c.reload()
                attrs = c.attrs
                state = attrs['State']
                
                container_list.append({
                    'id': c.id[:12],
                    'name': c.name,
                    'image': c.image.tags[0] if c.image.tags else 'unknown',
                    'status': state.get('Status', 'unknown'),
                    'running': state.get('Running', False),
                    'restarts': attrs.get('RestartCount', 0),
                    'created': attrs.get('Created', ''),
                    'ports': self._format_ports(c.attrs.get('NetworkSettings', {}).get('Ports', {}))
                })
            
            return container_list
        except Exception as e:
            logger.error(f"Error listing containers: {e}")
            return []
    
    def _format_ports(self, ports):
        """Format port mappings"""
        if not ports:
            return "None"
        
        port_list = []
        for container_port, host_bindings in ports.items():
            if host_bindings:
                for binding in host_bindings:
                    host_port = binding.get('HostPort', '')
                    port_list.append(f"{host_port}→{container_port}")
        
        return ", ".join(port_list) if port_list else "None"
    
    def start_container(self, container_name: str) -> tuple[bool, str]:
        """Start a container"""
        try:
            container = self.client.containers.get(container_name)
            container.start()
            logger.info(f"Started container: {container_name}")
            return True, f"Successfully started {container_name}"
        except docker.errors.NotFound:
            return False, f"Container {container_name} not found"
        except Exception as e:
            logger.error(f"Error starting {container_name}: {e}")
            return False, f"Error: {str(e)}"
    
    def stop_container(self, container_name: str) -> tuple[bool, str]:
        """Stop a container"""
        try:
            container = self.client.containers.get(container_name)
            container.stop(timeout=10)
            logger.info(f"Stopped container: {container_name}")
            return True, f"Successfully stopped {container_name}"
        except docker.errors.NotFound:
            return False, f"Container {container_name} not found"
        except Exception as e:
            logger.error(f"Error stopping {container_name}: {e}")
            return False, f"Error: {str(e)}"
    
    def restart_container(self, container_name: str) -> tuple[bool, str]:
        """Restart a container"""
        try:
            container = self.client.containers.get(container_name)
            container.restart(timeout=10)
            logger.info(f"Restarted container: {container_name}")
            return True, f"Successfully restarted {container_name}"
        except docker.errors.NotFound:
            return False, f"Container {container_name} not found"
        except Exception as e:
            logger.error(f"Error restarting {container_name}: {e}")
            return False, f"Error: {str(e)}"
    
    def remove_container(self, container_name: str, force: bool = False) -> tuple[bool, str]:
        """Remove a container"""
        try:
            container = self.client.containers.get(container_name)
            container.remove(force=force)
            logger.info(f"Removed container: {container_name}")
            return True, f"Successfully removed {container_name}"
        except docker.errors.NotFound:
            return False, f"Container {container_name} not found"
        except Exception as e:
            logger.error(f"Error removing {container_name}: {e}")
            return False, f"Error: {str(e)}"
    
    def create_container(self, 
                        image: str,
                        name: Optional[str] = None,
                        command: Optional[str] = None,
                        environment: Optional[Dict] = None,
                        ports: Optional[Dict] = None,
                        volumes: Optional[Dict] = None,
                        cpu_limit: Optional[float] = None,
                        memory_limit: Optional[str] = None,
                        detach: bool = True) -> tuple[bool, str]:
        """Create and start a new container"""
        try:
            # Pull image if not exists
            try:
                self.client.images.get(image)
            except docker.errors.ImageNotFound:
                logger.info(f"Pulling image: {image}")
                self.client.images.pull(image)
            
            # Prepare container config
            container_config = {
                'image': image,
                'detach': detach,
            }
            
            if name:
                container_config['name'] = name
            if command:
                container_config['command'] = command
            if environment:
                container_config['environment'] = environment
            if ports:
                container_config['ports'] = ports
            if volumes:
                container_config['volumes'] = volumes
            
            # Resource limits
            if cpu_limit or memory_limit:
                container_config['nano_cpus'] = int(cpu_limit * 1e9) if cpu_limit else None
                container_config['mem_limit'] = memory_limit
            
            # Create container
            container = self.client.containers.run(**container_config)
            
            container_id = container.id[:12] if hasattr(container, 'id') else 'unknown'
            logger.info(f"Created container: {name or container_id}")
            return True, f"Successfully created container: {name or container_id}"
            
        except docker.errors.ImageNotFound:
            return False, f"Image {image} not found"
        except docker.errors.APIError as e:
            logger.error(f"Docker API error: {e}")
            return False, f"Error: {str(e)}"
        except Exception as e:
            logger.error(f"Error creating container: {e}")
            return False, f"Error: {str(e)}"
    
    def get_container_logs(self, container_name: str, tail: int = 50) -> tuple[bool, str]:
        """Get container logs"""
        try:
            container = self.client.containers.get(container_name)
            logs = container.logs(tail=tail, timestamps=True).decode('utf-8')
            return True, logs
        except docker.errors.NotFound:
            return False, f"Container {container_name} not found"
        except Exception as e:
            logger.error(f"Error getting logs for {container_name}: {e}")
            return False, f"Error: {str(e)}"
    
    def inspect_container(self, container_name: str) -> tuple[bool, Dict]:
        """Get detailed container information"""
        try:
            container = self.client.containers.get(container_name)
            return True, container.attrs
        except docker.errors.NotFound:
            return False, {}
        except Exception as e:
            logger.error(f"Error inspecting {container_name}: {e}")
            return False, {}
    
    def list_images(self) -> List[Dict]:
        """List available Docker images"""
        try:
            images = self.client.images.list()
            image_list = []
            
            for img in images:
                image_list.append({
                    'id': img.id[:12] if hasattr(img, 'id') else 'unknown',
                    'tags': img.tags if img.tags else ['<none>'],
                    'size': f"{img.attrs.get('Size', 0) / (1024*1024):.1f} MB"
                })
            
            return image_list
        except Exception as e:
            logger.error(f"Error listing images: {e}")
            return []
    
    def pull_image(self, image_name: str) -> tuple[bool, str]:
        """Pull a Docker image"""
        try:
            self.client.images.pull(image_name)
            logger.info(f"Pulled image: {image_name}")
            return True, f"Successfully pulled {image_name}"
        except Exception as e:
            logger.error(f"Error pulling {image_name}: {e}")
            return False, f"Error: {str(e)}"
    
    def get_stats(self, container_name: str) -> tuple[bool, Dict]:
        """Get container resource stats"""
        try:
            container = self.client.containers.get(container_name)
            stats = container.stats(stream=False)
            
            # Calculate CPU percentage
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            cpu_count = stats['cpu_stats']['online_cpus']
            cpu_percent = (cpu_delta / system_delta) * cpu_count * 100.0 if system_delta > 0 else 0.0
            
            # Memory
            memory_usage = stats['memory_stats'].get('usage', 0) / (1024 * 1024)
            memory_limit = stats['memory_stats'].get('limit', 1) / (1024 * 1024)
            memory_percent = (memory_usage / memory_limit) * 100 if memory_limit > 0 else 0
            
            return True, {
                'cpu_percent': round(cpu_percent, 2),
                'memory_usage_mb': round(memory_usage, 2),
                'memory_limit_mb': round(memory_limit, 2),
                'memory_percent': round(memory_percent, 2),
                'pids': stats.get('pids_stats', {}).get('current', 0)
            }
        except Exception as e:
            logger.error(f"Error getting stats for {container_name}: {e}")
            return False, {}
