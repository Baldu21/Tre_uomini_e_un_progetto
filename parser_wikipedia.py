import asyncio
import re
from urllib.parse import urlparse
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

async def parse_wikipedia_page(url: str) -> dict:
    
    parsed_uri = urlparse(url)
    # Uso urlparse per spezzettare l'url in input, mi serve per beccare facilmente la base del sito.
    
    domain = parsed_uri.netloc
    # Mi salvo il dominio (tipo "it.wikipedia.org"). Lo devo per forza mettere nel JSON di output come chiedono le slide.
    
    browser_cfg = BrowserConfig(headless=True)
    # Imposto headless=True sennò mi si aprono mille finestre di Chrome mentre faccio i test. E poi quando metteremo tutto su Docker (per l'Obiettivo 5) crasherà tutto se non è nascosto.
    
    crawler_cfg = CrawlerRunConfig(cache_mode=CacheMode.BYPASS)
    # Metto BYPASS per bypassare la cache. Voglio che scarichi sempre la pagina aggiornata, non si sa mai.
    
    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        # Uso il context manager (async with) per far partire il crawler, così gestisce lui l'apertura e la chiusura del browser e non mi rimane roba appesa in memoria.
        
        result = await crawler.arun(url=url, config=crawler_cfg)
        # Il cuore del parser: visito l'url e aspetto che Crawl4AI faccia la magia e mi tiri giù la pagina.
        
        if not result.success:
            # Controllo base: se la richiesta fallisce (tipo pagina inesistente o timeout)...
            raise Exception(f"Errore durante il parsing: {result.error_message}")
            # ...lancio subito un'eccezione, meglio far esplodere il codice qui che portarsi dietro dati vuoti.
            
        title_match = re.search(r'<title>(.*?)</title>', result.html, re.IGNORECASE)
        # Vado giù di regex brutale sull'HTML grezzo per tirarmi fuori il tag <title>. È la via più veloce.
        
        title = title_match.group(1).replace(" - Wikipedia", "").strip() if title_match else "Titolo non trovato"
        # Pulisco il titolo togliendo la scritta fissa " - Wikipedia" che sporca e basta. Se non trova nulla metto un fallback per non far crashare le API dopo.
        
        output = {
            # Costruisco il dizionario. Le chiavi devono essere ESATTE identiche a quelle del prof sennò lo script di test automatico ci boccia malamente.
            
            "domain": domain,
            # Il dominio che ho estratto all'inizio.
            
            "url": url,
            # L'url originale che ho passato alla funzione.
            
            "title": title,
            # Il titolo pulito con la regex.
            
            "html_text": result.html,
            # Tutto l'HTML sporco e grezzo. Sulle slide dice che deve esserci per poterci rifare il parsing sopra in futuro.
            
            "parsed_text": result.markdown
            # Qui ci butto dentro il testo già convertito in markdown da Crawl4AI. Speriamo sia abbastanza pulito, sennò poi la metrica F1 fa schifo rispetto al Gold Standard.
        }
        
        return output
        # Ritorno il dizionario, pronto per essere sputato fuori dall'endpoint FastAPI.


# --- TEST DEL PARSER ---
async def main():
    
    url_test = "https://it.wikipedia.org/wiki/Minerva"
    # Uso la pagina di Minerva che c'era sulle slide come test al volo.
    
    print(f"Sto parsando l'URL: {url_test}...\n")
    # Un po' di print per capire se il codice sta girando o si è impiantato.
    
    try:
        risultato = await parse_wikipedia_page(url_test)
        # Chiamo il parser asincrono e prego.
        
        print(f"DOMINIO: {risultato['domain']}")
        # Controllo che il dominio sia giusto.
        
        print(f"TITOLO: {risultato['title']}")
        # Controllo che la regex abbia fatto il suo dovere.
        
        print(f"LUNGHEZZA HTML GREZZO: {len(risultato['html_text'])} caratteri")
        # Giusto per vedere quanta roba ha scaricato.
        
        print("\n--- ANTEPRIMA TESTO PULITO (MARKDOWN) ---")
        # Separatore visivo.
        
        print(risultato['parsed_text'][:500] + "...\n")
        # Stampo solo i primi 500 caratteri sennò mi intasa il terminale. Mi basta per vedere se ha tolto i tag HTML.
        
    except Exception as e:
        print(f"Ops, si è verificato un errore: {e}")
        # Se qualcosa va storto almeno capisco il perché senza panicare.

if __name__ == "__main__":
    
    asyncio.run(main())
    # Faccio partire il loop asincrono per il test locale.