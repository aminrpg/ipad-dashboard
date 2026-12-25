#!/usr/bin/env python3
"""
Enhanced PS5 Detection Script
Scans network for PS5 and attempts to get current game info
"""

import socket
import subprocess
import json
from concurrent.futures import ThreadPoolExecutor
import sys

# PS5 known ports
PS5_PORTS = [9295, 9296, 9297, 987, 988]  # Remote Play and other PS5 services

def ping_host(ip):
    """Quick ping check"""
    try:
        result = subprocess.run(
            ['ping', '-c', '1', '-W', '1', ip],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2
        )
        return result.returncode == 0
    except:
        return False

def check_ps5_port(ip, port):
    """Check if PS5-specific port is open"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except:
        return False

def scan_for_ps5(network_prefix="192.168.1"):
    """Scan network for PS5"""
    print(f"🔍 Scanning {network_prefix}.0/24 for PS5...")
    
    possible_hosts = []
    
    # Quick ping scan
    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = []
        for i in range(2, 255):
            ip = f"{network_prefix}.{i}"
            futures.append(executor.submit(ping_host, ip))
        
        for i, future in enumerate(futures):
            if future.result():
                ip = f"{network_prefix}.{i+2}"
                possible_hosts.append(ip)
                print(f"  ✓ Found active host: {ip}")
    
    # Check PS5-specific ports on active hosts
    ps5_candidates = []
    for ip in possible_hosts:
        for port in PS5_PORTS:
            if check_ps5_port(ip, port):
                ps5_candidates.append({'ip': ip, 'port': port})
                print(f"  🎮 PS5 port {port} open on {ip}")
                break
    
    return ps5_candidates

def get_mac_address(ip):
    """Get MAC address of device"""
    try:
        result = subprocess.run(
            ['arp', '-n', ip],
            capture_output=True,
            text=True
        )
        lines = result.stdout.split('\n')
        for line in lines:
            if ip in line:
                parts = line.split()
                if len(parts) >= 3:
                    return parts[2]
    except:
        pass
    return None

if __name__ == '__main__':
    network = sys.argv[1] if len(sys.argv) > 1 else "192.168.1"
    
    results = scan_for_ps5(network)
    
    if results:
        print(f"\n✅ Found {len(results)} PS5 device(s):")
        for ps5 in results:
            mac = get_mac_address(ps5['ip'])
            print(f"\n  IP: {ps5['ip']}")
            print(f"  Port: {ps5['port']}")
            if mac:
                print(f"  MAC: {mac}")
            
            # Save to config
            config = {
                'ps5_ip': ps5['ip'],
                'ps5_port': ps5['port'],
                'ps5_mac': mac
            }
            with open('ps5_config.json', 'w') as f:
                json.dump(config, f, indent=2)
            print(f"\n💾 Saved to ps5_config.json")
    else:
        print("\n❌ No PS5 found on the network")
        print("\nTips:")
        print("  - Make sure PS5 is turned ON (not in rest mode)")
        print("  - Check if PS5 is on the same network")
        print("  - Try running with sudo for better network access")
