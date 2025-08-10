#!/usr/bin/env python3
"""
World of Tanks Player Search Tool - CLEAN VERSION

Features:
- WoT API integration (super fast!)
- Gets ALL confirmed teams automatically
- Fallback to web scraping if needed
- Clean, optimized interface
"""

import re
import time
import threading
from typing import List, Tuple
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

# API dependencies (primary method)
try:
    import urllib3
    import json
    API_AVAILABLE = True
except ImportError:
    API_AVAILABLE = False

# Selenium dependencies (fallback only)
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


class WoTPlayerSearcher:
    """Fast WoT player searcher using API + fallback web scraping"""
    
    def __init__(self):
        self.base_url = "https://worldoftanks.eu"
        self.api_base = "https://worldoftanks.eu/tmsis/api/v1/tournament/teams/"
        self.http = urllib3.PoolManager() if API_AVAILABLE else None
        self.driver = None
    
    def search_player_in_tournament(self, tournament_id: str, player_name: str) -> Tuple[List[Tuple[str, bool, List[str]]], int]:
        """Main search method - tries API first, fallback to web scraping"""
        
        # Primary method: Fast API search
        if API_AVAILABLE:
            try:
                return self._search_via_api(tournament_id, player_name)
            except Exception as e:
                print(f" API search failed: {e}")
                print(" Falling back to web scraping...")
        
        # Fallback method: Web scraping
        if SELENIUM_AVAILABLE:
            return self._search_via_scraping(tournament_id, player_name)
        
        # No methods available
        raise Exception("Neither API nor Selenium available. Install: pip install urllib3 selenium")
    
    def _search_via_api(self, tournament_id: str, player_name: str) -> Tuple[List[Tuple[str, bool, List[str]]], int]:
        """Fast API-based search using WoT official API"""
        print(f"🚀 Using WoT API to search for '{player_name}' in tournament {tournament_id}")
        
        # Step 1: Get confirmed teams count
        url = f"{self.api_base}?filter[tournament_id]={tournament_id}&filter[status]=confirmed"
        response = self.http.request('GET', url)
        data = json.loads(response.data.decode('utf-8'))
        
        if data.get('status') == 'error':
            raise Exception(f"API Error: {data.get('message', 'Unknown error')}")
        
        total_count = data['data']['total_count']
        print(f" Found {total_count} confirmed teams in tournament")
        
        # Step 2: Get all teams data
        page_size = min(total_count, 1000)  # API limit
        url_full = f"{self.api_base}?filter[tournament_id]={tournament_id}&page[size]={page_size}&page[number]=1&filter[status]=confirmed"
        
        response = self.http.request('GET', url_full)
        data = json.loads(response.data.decode('utf-8'))
        
        if data.get('status') == 'error':
            raise Exception(f"API Error: {data.get('message', 'Unknown error')}")
        
        # Step 3: Search through all teams
        results = []
        player_name_lower = player_name.lower()
        found_count = 0
        
        print(f"🔍 Searching {len(data['data']['results'])} teams for player '{player_name}'...")
        
        for i, team in enumerate(data['data']['results'], 1):
            team_id = str(team['id'])
            team_url = f"{self.base_url}/en/tournaments/{tournament_id}/team/{team_id}/"
            
            # Check all players in team
            matching_players = []
            for player in team['players']:
                player_nick = player['nickname']
                if player_name_lower in player_nick.lower():
                    matching_players.append(player_nick)
            
            player_found = len(matching_players) > 0
            
            if player_found:
                found_count += 1
                print(f" FOUND! Team {team_id} ('{team['title']}'): {matching_players}")
            
            results.append((team_url, player_found, matching_players))
            
            # Progress update every 20 teams
            if i % 20 == 0:
                print(f"   Progress: {i}/{len(data['data']['results'])} teams checked")
        
        print(f" API search complete! Found player in {found_count}/{total_count} teams")
        return results, total_count
    
    def _search_via_scraping(self, tournament_id: str, player_name: str) -> Tuple[List[Tuple[str, bool, List[str]]], int]:
        """Fallback web scraping method"""
        print(f" Using web scraping fallback for '{player_name}' in tournament {tournament_id}")
        
        try:
            self._setup_browser()
            
            # Simple discovery method - get team links from tournament page
            tournament_url = f"{self.base_url}/en/tournaments/{tournament_id}/"
            self.driver.get(tournament_url)
            time.sleep(3)
            
            # Find team links
            team_links = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/team/')]")
            team_urls = []
            
            for link in team_links:
                href = link.get_attribute('href')
                if '/team/' in href and href not in team_urls:
                    team_urls.append(href)
            
            print(f" Found {len(team_urls)} teams via web scraping")
            
            # Search each team
            results = []
            player_name_lower = player_name.lower()
            found_count = 0
            
            for i, team_url in enumerate(team_urls, 1):
                print(f"🔍 Checking team {i}/{len(team_urls)}")
                
                try:
                    self.driver.get(team_url)
                    time.sleep(1)
                    
                    # Look for team management div
                    team_mgmt = self.driver.find_element(By.ID, "team_management")
                    content = team_mgmt.text
                    
                    # Extract player names
                    lines = content.split('\n')
                    matching_players = []
                    
                    for line in lines:
                        line = line.strip()
                        if (line and len(line) >= 3 and len(line) <= 25 and
                            not line.upper().startswith('PLAYERS') and
                            not line.upper().startswith('PLAYER WTR') and
                            not line.isdigit()):
                            
                            # Clean player name (remove WTR ratings)
                            clean_name = re.sub(r'\s+\d{1,5}(?:,\d{3})*$', '', line)
                            if clean_name and len(clean_name) >= 3:
                                if player_name_lower in clean_name.lower():
                                    matching_players.append(clean_name)
                    
                    player_found = len(matching_players) > 0
                    if player_found:
                        found_count += 1
                        print(f" FOUND! {matching_players}")
                    
                    results.append((team_url, player_found, matching_players))
                    
                except Exception:
                    results.append((team_url, False, []))
            
            print(f" Web scraping complete! Found player in {found_count} teams")
            return results, len(team_urls)
            
        finally:
            if self.driver:
                self.driver.quit()
                self.driver = None
    
    def _setup_browser(self):
        """Setup headless Chrome browser for fallback scraping"""
        if not SELENIUM_AVAILABLE:
            raise Exception("Selenium not available for fallback scraping")
        
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--log-level=3')
        options.add_argument('--disable-images')
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.set_page_load_timeout(15)
        self.driver.implicitly_wait(3)


class WoTSearchGUI:
    """Clean, optimized GUI"""
    
    def __init__(self):
        self.searcher = WoTPlayerSearcher()
        self._setup_gui()
    
    def _setup_gui(self):
        """Setup clean GUI interface"""
        self.root = tk.Tk()
        self.root.title("WoT Player Search")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, 
            text=" World of Tanks Player Search",
            font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 25))
        
        # Input section
        self._create_input_section(main_frame)
        
        # Results section
        self._create_results_section(main_frame)
        
        # Initial welcome message
        self._show_welcome_message()
    
    def _create_input_section(self, parent):
        """Create input fields and search button"""
        input_frame = ttk.LabelFrame(parent, text="Search Parameters", padding="15")
        input_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Tournament ID
        ttk.Label(input_frame, text="Tournament ID:", font=("Arial", 11)).pack(anchor=tk.W, pady=(0, 5))
        self.tournament_entry = ttk.Entry(input_frame, font=("Arial", 12))
        self.tournament_entry.pack(fill=tk.X, pady=(0, 15))
        self.tournament_entry.insert(0, "5000013201")
        
        # Player name
        ttk.Label(input_frame, text="Player Name:", font=("Arial", 11)).pack(anchor=tk.W, pady=(0, 5))
        self.player_entry = ttk.Entry(input_frame, font=("Arial", 12))
        self.player_entry.pack(fill=tk.X, pady=(0, 20))
        self.player_entry.insert(0, "vikasus")
        
        # Search button and progress
        button_frame = ttk.Frame(input_frame)
        button_frame.pack(fill=tk.X)
        
        self.search_button = ttk.Button(button_frame, 
            text="🔍 Search Player", 
            command=self._start_search,
            style="Accent.TButton")
        self.search_button.pack(side=tk.LEFT)
        
        # Status and progress
        status_frame = ttk.Frame(button_frame)
        status_frame.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(20, 0))
        
        self.status_var = tk.StringVar()
        self.status_var.set("Ready to search")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, font=("Arial", 10))
        status_label.pack(anchor=tk.E)
        
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=(5, 0))
    
    def _create_results_section(self, parent):
        """Create results display area"""
        results_frame = ttk.LabelFrame(parent, text="Search Results", padding="15")
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        self.results_text = scrolledtext.ScrolledText(results_frame, 
            wrap=tk.WORD, 
            font=("Consolas", 10),
            height=30)
        self.results_text.pack(fill=tk.BOTH, expand=True)
    
    def _show_welcome_message(self):
        """Show initial welcome message"""
        self.results_text.insert(tk.END, " WORLD OF TANKS PLAYER SEARCH\n")
        self.results_text.insert(tk.END, "=" * 50 + "\n\n")
        
        if API_AVAILABLE:
            self.results_text.insert(tk.END, " WoT API available - super fast search!\n")
            self.results_text.insert(tk.END, " Gets ALL confirmed teams instantly\n")
        else:
            self.results_text.insert(tk.END, " API not available - install urllib3 for faster search\n")
        
        if SELENIUM_AVAILABLE:
            self.results_text.insert(tk.END, " Web scraping fallback available\n")
        else:
            self.results_text.insert(tk.END, " Selenium not available - install for fallback support\n")
        
        self.results_text.insert(tk.END, "\n Instructions:\n")
        self.results_text.insert(tk.END, "1. Enter tournament ID (e.g., 5000013201)\n")
        self.results_text.insert(tk.END, "2. Enter player name to search for\n")
        self.results_text.insert(tk.END, "3. Click 'Search Player' and wait for results\n\n")
        self.results_text.insert(tk.END, "The tool will automatically find ALL confirmed teams and search them!\n")
    
    def _start_search(self):
        """Start the search process"""
        # Validate inputs
        tournament_input = self.tournament_entry.get().strip()
        player_name = self.player_entry.get().strip()
        
        if not tournament_input or not player_name:
            messagebox.showerror("Error", "Please enter both tournament ID and player name")
            return
        
        # Extract tournament ID
        tournament_match = re.search(r'(\d{10,})', tournament_input)
        if not tournament_match:
            messagebox.showerror("Error", "Invalid tournament ID format")
            return
        
        tournament_id = tournament_match.group(1)
        
        # Start search
        self.search_button.config(state='disabled')
        self.progress.start()
        self.status_var.set("Searching...")
        
        # Clear results and show search header
        self.results_text.delete(1.0, tk.END)
        self._show_search_header(player_name, tournament_id)
        
        # Start search in background thread
        search_thread = threading.Thread(
            target=self._perform_search,
            args=(tournament_id, player_name),
            daemon=True
        )
        search_thread.start()
    
    def _show_search_header(self, player_name: str, tournament_id: str):
        """Show search progress header"""
        self.results_text.insert(tk.END, f" SEARCHING FOR '{player_name}' IN TOURNAMENT {tournament_id}\n")
        self.results_text.insert(tk.END, "=" * 70 + "\n\n")
        
        if API_AVAILABLE:
            self.results_text.insert(tk.END, " Using WoT API for instant team discovery...\n")
            self.results_text.insert(tk.END, " Getting ALL confirmed teams automatically...\n")
            self.results_text.insert(tk.END, " This should take just a few seconds!\n\n")
        else:
            self.results_text.insert(tk.END, " Using web scraping (API not available)...\n")
            self.results_text.insert(tk.END, " This may take 2-5 minutes...\n\n")
    
    def _perform_search(self, tournament_id: str, player_name: str):
        """Perform search in background thread"""
        try:
            results, confirmed_count = self.searcher.search_player_in_tournament(tournament_id, player_name)
            self.root.after(0, self._display_results, results, player_name, tournament_id, confirmed_count)
        except Exception as e:
            self.root.after(0, self._display_error, str(e))
    
    def _display_results(self, results: List[Tuple[str, bool, List[str]]], player_name: str, tournament_id: str, confirmed_count: int):
        """Display search results"""
        self.progress.stop()
        self.search_button.config(state='normal')
        
        total_teams = len(results)
        teams_with_player = sum(1 for _, found, _ in results if found)
        total_matches = sum(len(matches) for _, _, matches in results)
        
        # Clear and show results
        self.results_text.delete(1.0, tk.END)
        
        # Header
        self.results_text.insert(tk.END, f" SEARCH RESULTS FOR '{player_name}'\n")
        self.results_text.insert(tk.END, f"Tournament: {tournament_id}\n")
        self.results_text.insert(tk.END, "=" * 70 + "\n\n")
        
        # Summary
        self.results_text.insert(tk.END, " SUMMARY:\n")
        self.results_text.insert(tk.END, f"   Confirmed teams: {confirmed_count}\n")
        self.results_text.insert(tk.END, f"   Teams searched: {total_teams}\n")
        self.results_text.insert(tk.END, f"   Teams with player: {teams_with_player}\n")
        self.results_text.insert(tk.END, f"   Total matches: {total_matches}\n\n")
        
        if teams_with_player > 0:
            # Show found teams
            self.results_text.insert(tk.END, f" TEAMS WHERE '{player_name}' WAS FOUND:\n")
            self.results_text.insert(tk.END, "-" * 50 + "\n")
            
            for team_url, found, matching_players in results:
                if found:
                    team_id = re.search(r'/team/(\d+)', team_url)
                    team_id = team_id.group(1) if team_id else "Unknown"
                    
                    self.results_text.insert(tk.END, f" Team ID: {team_id}\n")
                    self.results_text.insert(tk.END, f" URL: {team_url}\n")
                    self.results_text.insert(tk.END, f" Players: {', '.join(matching_players)}\n\n")
        else:
            self.results_text.insert(tk.END, f" Player '{player_name}' was not found in any team.\n")
            self.results_text.insert(tk.END, f"   Searched all {total_teams} teams.\n\n")
        
        # Update status
        self.status_var.set(f"Complete! Found in {teams_with_player}/{total_teams} teams")
        
        # Show notification
        if teams_with_player > 0:
            messagebox.showinfo("Player Found!", 
                f"'{player_name}' found in {teams_with_player} team(s)!")
        else:
            messagebox.showinfo("Player Not Found", 
                f"'{player_name}' was not found in any teams.")
    
    def _display_error(self, error_message: str):
        """Display error message"""
        self.progress.stop()
        self.search_button.config(state='normal')
        self.status_var.set("Error occurred")
        
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, f" ERROR: {error_message}\n\n")
        self.results_text.insert(tk.END, " Troubleshooting:\n")
        self.results_text.insert(tk.END, "• Check internet connection\n")
        self.results_text.insert(tk.END, "• Verify tournament ID is correct\n")
        self.results_text.insert(tk.END, "• Install missing dependencies:\n")
        self.results_text.insert(tk.END, "  pip install urllib3 selenium\n")
        
        messagebox.showerror("Search Error", f"Error: {error_message}")
    
    def run(self):
        """Run the application"""
        self.root.mainloop()


def main():
    """Main function"""
    print(" World of Tanks Player Search Tool")
    print("=" * 40)
    
    if API_AVAILABLE:
        print(" WoT API available - fast search enabled")
    else:
        print(" WoT API not available - install urllib3")
    
    if SELENIUM_AVAILABLE:
        print(" Selenium available - fallback enabled")
    else:
        print(" Selenium not available - install selenium")
    
    print("=" * 40)
    
    app = WoTSearchGUI()
    app.run()


if __name__ == "__main__":
    main()
