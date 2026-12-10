"""Prueba de interfaz real con audio sintético, servidor HTTP y Playwright."""

import argparse
import json
import math
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
from app.server import MixCheckServer
from perfil_mvp import prepare
from test_mvp import encode_reference, synthetic_audio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    engine = parser.add_mutually_exclusive_group()
    engine.add_argument('--canal', help='chrome o msedge si ya está instalado; por defecto Chromium de Playwright')
    engine.add_argument('--ejecutable', type=Path, help='Ruta a un Chromium instalado fuera de Playwright')
    parser.add_argument('--evidencia', type=Path, default=ROOT / 'data/privado/mvp/navegador.json')
    parser.add_argument('--captura', type=Path, default=ROOT / 'data/privado/mvp/navegador.png')
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright, expect
    with tempfile.TemporaryDirectory() as folder:
        directory = Path(folder)
        artifact, manifest = prepare(directory / 'perfiles')
        audio = directory / 'audio_nuevo_sintetico.wav'; synthetic_audio(audio)
        refs = [encode_reference(audio, directory / 'referencia_0.mp3', -3), directory / 'referencia_1.mp3']
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(audio), '-af',
                        'volume=-9dB,bass=g=12:f=85', '-codec:a', 'libmp3lame', str(refs[1])], check=True)
        with MixCheckServer(('127.0.0.1', 0), artifact, manifest, directory / 'diagnostico.jsonl') as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel=args.canal, executable_path=args.ejecutable, headless=True)
                    page = browser.new_page(viewport={'width':1280,'height':1200})
                    errors=[]; requests=[]
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.on('request', lambda request: requests.append(request.url) if request.url.endswith('/api/analyze') else None)
                    page.goto(f'http://127.0.0.1:{server.server_port}')
                    page.evaluate('''() => {
                        const start = AudioBufferSourceNode.prototype.start;
                        window.mixcheckPlayback = [];
                        AudioBufferSourceNode.prototype.start = function (...args) {
                            window.mixcheckPlayback.push(args);
                            return start.apply(this, args);
                        };
                    }''')
                    page.locator('#audio').set_input_files(audio)
                    page.locator('#add-passage').click(); expect(page.locator('.passage-name')).to_have_count(3)
                    page.locator('.remove').last.click(); expect(page.locator('.passage-name')).to_have_count(2)
                    page.locator('#analyze').click()
                    expect(page.locator('#analyze')).to_be_disabled()
                    expect(page.locator('#result')).to_be_visible(timeout=180000)
                    expect(page.locator('#analyze')).to_be_enabled()
                    expect(page.locator('#bands tr')).to_have_count(6)
                    expect(page.locator('#bands tr[data-tone]')).to_have_count(6)
                    expect(page.locator('#bands tr[data-tone="red"]').first).to_be_visible()
                    expect(page.locator('#bands .observed-note').first).to_be_visible()
                    expect(page.locator('#bands .observed-range')).to_have_count(6)
                    expect(page.locator('#similarity-legend')).to_be_visible()
                    expect(page.locator('#review-title')).to_be_visible()
                    expect(page.locator('#review-findings li').first).to_be_visible()
                    expect(page.locator('#review-findings .review-source-labels').first).to_contain_text('Perfil fijo')
                    page.locator('#review-findings input').first.check()
                    expect(page.locator('#review-progress')).to_contain_text('1 de')
                    expect(page.locator('#reference-choice')).to_be_hidden()
                    expect(page.locator('#range-note')).to_contain_text('mediana del perfil')
                    expect(page.locator('.metric-card')).to_have_count(4)
                    expect(page.locator('.metric-reference')).to_have_count(4)
                    expect(page.locator('#band-reviews details')).to_have_count(6)
                    expect(page.locator('#context details')).to_have_count(4)
                    grave_review=page.locator('#band-reviews [data-check="energia_grave_pct"]')
                    grave_review.locator('summary').click()
                    expect(grave_review.get_by_role('link')).to_have_attribute('href','#revision-energia_grave_pct')
                    expect(page.locator('#revision-energia_grave_pct')).to_contain_text('90 y 180 Hz')
                    expect(page.locator('#revision-energia_grave_pct')).to_contain_text('Cómo comprobarlo')
                    example=page.evaluate('''() => contextChecks({
                        metricas:{lufs_i:-14.02,true_peak_dbtp:-0.23,cresta_db:15.43,rango_rms_db:6.12},
                        diferencias:{}
                    },{lufs_i:-10.07,true_peak_dbtp:-0.07,cresta_db:10.88,rango_rms_db:9.97},'mastering')''')
                    assert '+3,72 dBTP' in example[0]['trial']
                    assert 'ganancia de clip' in example[2]['trial']
                    assert 'compresión de bus' in example[3]['trial']
                    loudness=page.locator('.metric-card[data-metric="lufs_i"]')
                    expect(loudness).to_contain_text('Mediana del perfil')
                    expect(loudness).to_contain_text('Rango P05–P95')
                    expect(loudness.locator('.metric-reference dd').last).to_have_text(re.compile(r'[+−]\d+,\d{2} LU$'))
                    expect(page.locator('.model-evidence')).to_have_count(0)
                    assert len(requests)==1, requests
                    tooltip=page.get_by_role('tooltip')
                    page.locator('#bands tr').first.hover()
                    expect(tooltip).to_contain_text('20 y 60 Hz')
                    page.keyboard.press('Escape')
                    expect(tooltip).to_be_hidden()
                    page.get_by_role('button', name='Qué significa Sonoridad integrada').focus()
                    expect(tooltip).to_contain_text('20 segundos analizados')
                    page.locator('#play-passage').click()
                    expect(page.locator('#playback-message')).to_contain_text('Reproduciendo pasaje')
                    playback = page.evaluate('window.mixcheckPlayback')
                    assert playback == [[0, 0, 20]], playback
                    page.locator('.passage-tab').nth(1).click()
                    expect(page.locator('#play-passage')).to_have_attribute('aria-pressed','false')
                    expect(page.locator('#playback-interval')).to_contain_text('B · 20–40 s')
                    page.locator('#play-passage').click()
                    expect(page.locator('#playback-message')).to_contain_text('Reproduciendo pasaje')
                    playback = page.evaluate('window.mixcheckPlayback')
                    assert playback == [[0, 0, 20], [0, 20, 20]], playback
                    page.locator('#play-passage').click()
                    expect(page.locator('#play-passage')).to_have_attribute('aria-pressed','false')
                    expect(page.locator('#tonal-title')).to_contain_text('B · 20–40 s')
                    assert len(requests)==1, 'Cambiar de pasaje provocó otro análisis'
                    assert 'NaN' not in page.locator('#result').inner_text()
                    page.locator('#experimental-mode').check()
                    expect(page.locator('#result')).to_be_hidden()
                    page.locator('#analyze').click(); expect(page.locator('#result')).to_be_visible(timeout=180000)
                    model_details=page.locator('#review-findings li .model-evidence')
                    expect(model_details).to_have_count(1)
                    model_details.locator('summary').click()
                    expect(model_details).to_contain_text('Distancia simulada')
                    expect(model_details).to_contain_text('umbral')
                    expect(model_details).to_contain_text('Orden de escucha')
                    expect(model_details).not_to_contain_text('Qué probar')
                    expect(page.locator('#review-findings')).to_contain_text('Modelo de anomalías')
                    expect(page.locator('#experimental')).to_have_count(0)
                    page.locator('#play-passage').click()
                    expect(page.locator('#playback-message')).to_contain_text('Reproduciendo pasaje')
                    assert page.evaluate('window.mixcheckPlayback.at(-1)') == [0, 0, 20]
                    request_count = len(requests)
                    page.locator('.passage-tab').nth(1).click()
                    expect(page.locator('#playback-interval')).to_contain_text('B · 20–40 s')
                    expect(page.locator('#play-passage')).to_have_attribute('aria-pressed', 'false')
                    expect(model_details).to_be_visible()
                    assert len(requests) == request_count
                    args.captura.parent.mkdir(parents=True,exist_ok=True)
                    page.screenshot(path=str(args.captura),full_page=True)
                    page.locator('#stage').select_option('mezcla'); expect(page.locator('#result')).to_be_hidden()
                    page.locator('#analyze').click(); expect(page.locator('#result')).to_be_visible(timeout=180000)
                    expect(page.locator('#passage-notice')).to_contain_text('Contexto no comparable')
                    assert page.locator('#bands td:nth-child(4)').all_text_contents() == ['—']*6
                    expect(page.locator('#bands tr[data-tone]')).to_have_count(0)
                    expect(page.locator('#similarity-legend')).to_be_hidden()
                    expect(page.locator('.metric-card')).to_have_count(4)
                    expect(page.locator('.metric-reference')).to_have_count(0)
                    page.locator('#group').select_option('reggaeton')
                    page.locator('#references').set_input_files(refs)
                    wave = page.locator('.reference-wave').first
                    expect(page.locator('.reference-wave:visible')).to_have_count(2)
                    assert wave.locator('canvas').evaluate('''canvas =>
                        canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data.some(value => value > 0)''')
                    start = page.locator('.reference-start').first
                    slider = page.locator('.reference-slider').first
                    listen = page.locator('.reference-play').first
                    start.fill('5')
                    expect(slider).to_have_value('5')
                    expect(page.locator('.reference-interval').first).to_have_text('5–25 s')
                    listen.click()
                    expect(page.locator('.reference-playback-message').first).to_contain_text('Reproduciendo pasaje')
                    assert page.evaluate('window.mixcheckPlayback.at(-1)') == [0, 5, 20]
                    wave.scroll_into_view_if_needed()
                    bounds = wave.bounding_box()
                    x = bounds['x'] + bounds['width'] * .25
                    y = bounds['y'] + bounds['height'] / 2
                    page.mouse.move(x, y); page.mouse.down()
                    page.mouse.move(x + bounds['width'] * .2, y, steps=4); page.mouse.up()
                    assert 12.5 < float(start.input_value()) < 13.5
                    expect(listen).to_have_attribute('aria-pressed', 'false')
                    start.fill('5')
                    slider.press('ArrowRight')
                    expect(start).to_have_value('5.01')
                    start.fill('5')
                    page.locator('#analyze').click()
                    expect(page.locator('#personal-summary')).to_contain_text('2 de 2 referencias válidas', timeout=180000)
                    expect(page.locator('.passage-tab').first).to_contain_text('Comparación con referencia')
                    expect(page.locator('#personal-metrics tr')).to_have_count(10)
                    expect(page.locator('.model-evidence')).to_have_count(0)
                    expect(page.locator('#review-findings')).to_contain_text('Tu referencia')
                    expect(page.locator('#reference-statuses li').first).to_contain_text('5–25 s')
                    expect(page.locator('#personal-center-label')).to_have_text('Mediana')
                    expect(page.locator('#bands tr[data-tone]')).to_have_count(6)
                    expect(page.locator('#similarity-legend li')).to_have_count(4)
                    assert page.evaluate('''() => [10.4,11,12,14].map(value => tonalCloseness(value,10).color)''') == [
                        'purple', 'green', 'orange', 'red']
                    assert page.evaluate('tonalCloseness(.03,0).distance') == 3
                    page.locator('#reference-choice').select_option('1')
                    expect(page.locator('#personal-center-label')).to_have_text('Referencia')
                    expect(page.locator('#tonal-center-label')).to_have_text('Referencia')
                    expect(page.locator('#context .metric-reference')).to_have_count(4)
                    expect(page.locator('#context .metric-reference').first).to_contain_text('Referencia seleccionada')
                    individual_evidence=grave_review.locator('.technical-evidence').text_content()
                    expect(page.locator('#bands tr[data-tone="red"]').first).to_be_visible()
                    expect(page.locator('#play-comparison')).to_be_visible()
                    expect(page.locator('#ab-level')).to_be_checked()
                    target_gain, reference_gain = page.evaluate('comparisonAttenuation(-10,-16)')
                    assert math.isclose(target_gain, 10**(-6/20)) and reference_gain == 1
                    request_count = len(requests)
                    page.locator('#review-focus').select_option('mastering')
                    expect(page.locator('#review-source')).to_contain_text('tus referencias')
                    page.locator('#audition-mono').check()
                    page.locator('#play-comparison').click()
                    expect(page.locator('#playback-message')).to_contain_text('Reproduciendo pasaje')
                    assert page.evaluate('window.mixcheckPlayback.at(-1)') == [0,0,20]
                    assert page.evaluate('playbackGain.channelCount === 1 && playbackGain.channelCountMode === "explicit"')
                    page.locator('#play-comparison').click()
                    assert len(requests) == request_count
                    page.set_viewport_size({'width':390,'height':844})
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), page.evaluate(
                        '''() => Array.from(document.querySelectorAll('body *')).filter(node =>
                        !node.closest('table') && node.getBoundingClientRect().right > window.innerWidth + 1)
                        .slice(0,12).map(node => [node.tagName,node.id,node.className,node.getBoundingClientRect().right])''')
                    page.set_viewport_size({'width':1280,'height':1200})
                    page.locator('#reference-choice').select_option('0')
                    assert grave_review.locator('.technical-evidence').text_content() != individual_evidence
                    expect(page.locator('#bands tr[data-tone="purple"]')).to_have_count(6)
                    page.locator('#reference-choice').select_option('1')
                    page.locator('.passage-tab').nth(1).click()
                    expect(page.locator('#reference-choice')).to_have_value('1')
                    page.locator('#clear-references').click()
                    expect(page.locator('#result')).to_be_hidden()
                    page.locator('#group').select_option('hip_hop_instrumental')
                    page.locator('#stage').select_option('publicada')
                    page.locator('.passage-start').nth(1).fill('39')
                    page.locator('#analyze').click(); expect(page.locator('#result')).to_be_visible(timeout=180000)
                    page.locator('.passage-tab').nth(1).click(); expect(page.locator('#measurements')).to_be_hidden()
                    expect(page.locator('#passage-notice')).to_contain_text('Pasaje no válido')
                    expect(page.locator('#play-passage')).to_be_hidden()
                    page.locator('.passage-tab').nth(0).click(); expect(page.locator('#measurements')).to_be_visible()
                    page.route('**/api/analyze', lambda route: route.fulfill(status=500, json={'error':'Fallo simulado de ejecución'}))
                    page.locator('#analyze').click(); expect(page.locator('#message')).to_contain_text('Fallo simulado')
                    expect(page.locator('#result')).to_be_hidden(); expect(page.locator('#analyze')).to_be_enabled()
                    assert not errors, errors
                    browser.close()
            finally:
                server.shutdown(); worker.join()
        evidence={'tipo':'Interfaz real en navegador, además de las pruebas de API', 'audio':'Sintético nuevo, 40,2 s; no es evidencia musical',
                  'dos_pasajes_y_cambio_sin_recalculo':True,'agregar_quitar':True,'formulario_conservado_y_bloqueado':True,
                  'escucha_limitada_y_detenida_al_cambiar_pasaje':True,'ayudas_por_raton_y_teclado':True,
                  'comparacion_del_contexto_y_ausencia_fuera_del_perfil':True,'experimental_explicito':True,'contexto_no_comparable':True,'resultado_parcial':True,
                  'referencias_personales_mediana_individual_y_reggaeton':True,
                  'onda_seleccion_arrastrable_teclado_y_escucha_referencia':True,'cercania_relativa_por_banda_y_cambio_de_referencia':True,
                  'explicacion_del_modelo_y_escucha_por_pasaje':True,
                  'colores_del_perfil_fijo_con_rango_observado':True,
                  'asistente_local_objetivo_lista_de_revision_y_ab':True,'escucha_en_mono':True,'interfaz_sin_desbordamiento_movil':True,
                  'consejos_por_seis_bandas_cuatro_metricas_y_referencia_activa':True,
                  'explicacion_integrada_y_origen_por_recomendacion':True,
                  'error_simulado_sin_resultados_antiguos':True,'errores_javascript':errors,'perfil_version':manifest['version']}
        args.evidencia.parent.mkdir(parents=True,exist_ok=True)
        args.evidencia.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(evidence,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
