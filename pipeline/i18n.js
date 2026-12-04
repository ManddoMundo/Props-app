/* ==========================================================================
   Fair Line languages (v4.5.0). DISPLAY ONLY: no model, pick policy or tracking code reads anything in this file.
   The page is still written in English. This layer swaps what is on screen for Spanish after the page draws it,
   and puts the English back when the reader switches. Anything without an entry below simply stays in English.

   How to add text:
   - ES: the English text exactly as it shows on screen -> the Spanish. Write # where a number goes (12, 4.5, -110,
     54.6%, $25.00, 7:30 all count as one #). Numbers are carried over in order; use #1 #2 to reorder.
   - RX: for text that carries a name (a player, a team): a pattern and a function that builds the Spanish.
   - Betting terms stay as US sportsbooks print them (Armanddo, Nov 30 2026): Over, Under, Parlay, Spread, Moneyline,
     Props, Pick, and the stat short forms (PTS, REB, AST, REC YDS...).
   This file is poured into the page by build.py at the I18N placeholder, inside the page's own script.
   ========================================================================== */
const I18N = (() => {
  const KEY = 'fl-lang';
  const ES = {
    /* v4.11.0 the College page (main labels; team names, notes and the long explanations stay in English) */
    'Pro and college': 'Pro y universitario', 'Pro': 'Pro', 'College': 'Universitario', 'College hoops': 'Baloncesto universitario', 'Slate': 'Cartelera', 'Rankings': 'Clasificación',
    'Matchup': 'Duelo', 'Paper test': 'Prueba en papel', 'Page': 'Página', 'Day': 'Día', 'Show': 'Mostrar', 'Order': 'Orden', 'Paper picks': 'Picks en papel', 'Paper pick': 'Pick en papel',
    'Tip-off': 'Hora de inicio', 'Biggest gap': 'Mayor diferencia', 'Best teams': 'Mejores equipos', 'Game of the day': 'Juego del día', 'Winner': 'Ganador', 'To win': 'Para ganar',
    'Sat last game': 'No jugó el último', 'Compare the two teams': 'Comparar los dos equipos', 'Power rankings': 'Clasificación de poder', 'Find a team': 'Buscar un equipo', 'Against': 'Contra',
    'Where': 'Dónde', 'Neutral floor': 'Cancha neutral', 'Model line': 'Línea del modelo', 'Net rating': 'Rating neto', 'Offense per #': 'Ataque por #', 'Defense per #': 'Defensa por #',
    'Pace': 'Ritmo', 'Schedule so far': 'Calendario hasta hoy', 'Own home edge': 'Ventaja propia en casa', 'Market memory': 'Memoria del mercado', 'The paper test': 'La prueba en papel',
    'Winners': 'Ganadores', 'With a line': 'Con línea', 'Lines pulled': 'Líneas tomadas', 'Model against the book': 'El modelo contra la casa', 'no line yet': 'aún sin línea',
    'Any two teams': 'Dos equipos cualquiera', 'Winners, this season': 'Ganadores, esta temporada', 'Avg miss, points': 'Error medio, puntos', 'Paper picks, first line': 'Picks en papel, primera línea',
    'Tested at the close': 'Probado al cierre', 'The picker this season': 'El modelo esta temporada', 'First line of the day': 'Primera línea del día', 'Line moved our way': 'La línea se movió a favor',
    'Same rule at the last line': 'Misma regla en la última línea', 'Clean record at the close': 'Récord limpio al cierre', 'Against the closing spread': 'Contra el spread de cierre',
    'Projection only, no totals picks': 'Solo proyección, sin picks de totales', 'What this page is, and how far to trust it': 'Qué es esta página y cuánto confiar en ella',
    /* v4.21.0 the card heading by date, the Finished rule, Share, the website row and the footer links */
    "Last night's card": 'La cartelera de anoche', "Today's card": 'La cartelera de hoy', "Tomorrow's card": 'La cartelera de mañana', "Yesterday's card": 'La cartelera de ayer',
    "This week's card": 'La cartelera de la semana', 'The next card': 'La próxima cartelera',
    'Started or finished': 'Empezados o terminados', 'All of these have started or finished': 'Todos estos ya empezaron o terminaron', 'Still to play': 'Por jugar',
    'the next slate posts with the morning run': 'la próxima cartelera sale con la corrida de la mañana',
    'Share': 'Compartir', 'Link copied': 'Enlace copiado', 'Copy failed': 'No se pudo copiar',
    'Free account:': 'Cuenta gratis:', 'get the card each morning': 'recibe la cartelera cada mañana', 'Hide this line': 'Ocultar esta línea', 'Fair Line website': 'Sitio web de Fair Line',
    'Terms': 'Términos', 'Privacy': 'Privacidad', 'Responsible Play': 'Juego responsable', 'CBB, college basketball': 'CBB, baloncesto universitario', 'Table': 'Tabla',
    /* sections and pages */
    'Desk': 'Mesa', 'Games': 'Juegos', 'Research': 'Análisis', 'Record': 'Récord', 'The desk': 'La mesa', 'Board': 'Tablero',
    'Matchups': 'Duelos', 'Stress test': 'Prueba de estrés', 'Game record': 'Récord de juegos', 'Your book': 'Tu libro', 'Model': 'Modelo',
    'Slate': 'Cartelera', 'Stats through': 'Datos hasta', 'Updated': 'Actualizado', 'Stale': 'Atrasado',
    /* mastheads */
    'The big board': 'El gran tablero', 'Stress test the lineup': 'Pon a prueba la alineación', 'The model audit': 'La auditoría del modelo',
    'Game picks': 'Picks de juegos', 'Weather report': 'Reporte del clima', 'Research room': 'Sala de análisis',
    'Every game, ten thousand times': 'Cada juego, diez mil veces', 'Pack a parlay': 'Arma un parlay',
    'Logged before tip at the best price across seven books. Paper only.': 'Registrado antes del salto inicial al mejor precio entre siete casas. Solo en papel.',
    'Logged before kickoff at the best price across seven books. Paper only.': 'Registrado antes de la patada inicial al mejor precio entre siete casas. Solo en papel.',
    'NBA game picks, tested and logged': 'Picks de juegos NBA, probados y registrados', 'NFL game picks, tested and logged': 'Picks de juegos NFL, probados y registrados',
    'Matchups, trends and hit rates': 'Duelos, tendencias y tasas de acierto', 'NBA matchup sheets and trends by split.': 'Hojas de duelos NBA y tendencias por situación.',
    'Hit rates against tonight\'s lines': 'Tasas de acierto contra las líneas de esta noche',
    'Week # · # games · kickoff forecast': 'Semana # · # juegos · pronóstico para la patada inicial',
    /* the desk */
    'On air': 'Al aire', 'Desk record, NBA and NFL': 'Récord de la mesa, NBA y NFL', 'Hit rate': 'Tasa de acierto', 'Units': 'Unidades', 'Line value': 'Valor de línea',
    'needs # to break even': 'necesita # para salir a mano', '# a unit staked, # bets': '# por unidad, # apuestas',
    '# of # tracked beat the later line': '# de # superaron la línea posterior', 'Hold': 'En espera', 'HOLD': 'EN ESPERA', 'On hold': 'En espera',
    'OPEN': 'ABIERTO', 'PAID': 'PAGADO', 'LOST': 'PERDIDO', 'VOID': 'ANULADO', 'PAID #': 'PAGADO #', 'LOST #': 'PERDIDO #',
    'Edge plays': 'Jugadas con ventaja', 'Confident plays': 'Jugadas de confianza', 'Stakes': 'Montos', 'leans': 'tendencias', 'evening pass': 'pase de la tarde',
    'Also on the slate': 'También en la cartelera', 'game prices and the research rooms': 'precios de juegos y las salas de análisis',
    'Game prices at Hard Rock': 'Precios de juegos en Hard Rock', 'No game price beat the market': 'Ningún precio de juego le ganó al mercado',
    'Shadow, not staked.': 'En sombra, sin apostar.', 'Shadow, not staked': 'En sombra, sin apostar', 'See the ranked board': 'Ver el tablero por rango',
    'Passed on': 'Descartados', 'The ledger': 'El libro mayor', 'By market': 'Por mercado', 'By rating': 'Por nota', 'On the spike': 'En el pincho', 'Riffle': 'Hojear',
    'Tonight\'s card': 'La cartelera de esta noche', 'Best bet': 'Mejor apuesta', 'No open tickets': 'Sin boletos abiertos', 'Draft night': 'Noche de draft',
    'On the clock': 'En turno', 'The pick is in': 'El pick está listo', 'Track record and how far to trust it': 'Historial y cuánto confiar en él',
    '# paid · # lost · # void': '# pagados · # perdidos · # anulados', '# paid · # lost': '# pagados · # perdidos',
    '# logged in the NBA': '# registrados en la NBA', '# logged in the NFL': '# registrados en la NFL', 'Dig in': 'A fondo',
    /* cards and the memo */
    'Edge': 'Ventaja', 'Grade': 'Nota', 'Desk proj.': 'Proy. mesa', 'Fair line': 'Línea justa', 'Books': 'Casas', 'Odds': 'Cuotas', 'Desk said': 'La mesa dijo',
    'Result': 'Resultado', 'Desk number': 'Número de la mesa', 'Desk no.': 'N.º mesa', 'Desk says': 'La mesa dice', 'Needs': 'Necesita', 'Form': 'Forma', 'Math': 'Cuentas',
    'What beats it': 'Qué lo tumba', 'The pick': 'El pick', 'points': 'puntos', 'receiving yards': 'yardas por recepción', 'Other books': 'Otras casas',
    'Hard Rock, no cut': 'Hard Rock, sin comisión', 'Gambling problem? Call': '¿Problemas con el juego? Llama al', 'Model alone': 'Solo el modelo', 'Model, centred': 'Modelo, centrado', 'Lineup': 'Alineación', 'Matchup': 'Duelo',
    'Case file': 'Expediente', 'Lean over': 'Tiende al Over', 'Lean under': 'Tiende al Under', 'Lean yes': 'Tiende al sí', 'Lean no': 'Tiende al no', 'Lean': 'Tendencia',
    'Pace': 'Ritmo', 'Line move': 'Movimiento de línea', 'Consensus': 'Consenso', 'Watch list': 'Lista de seguimiento', 'Injuries': 'Lesiones', 'Catches': 'Recepciones',
    'Yards': 'Yardas', 'Market': 'Mercado', 'Order': 'Orden', 'Player': 'Jugador', 'Team': 'Equipo', 'no play': 'sin jugada', 'Open': 'Abrir', 'Out': 'Fuera',
    'Questionable': 'Dudoso', 'Where his runs land': 'Dónde caen sus corridas', 'Projected · line': 'Proyectado · línea', 'Picks · best price': 'Picks · mejor precio',
    'Open the memo': 'Abrir el memo', '+ Watch': '+ Seguir', 'Open the full memo and move the line': 'Abrir el memo completo y mover la línea',
    'Would not be picked now.': 'Hoy no se elegiría.', 'Could not be retested.': 'No se pudo volver a probar.', 'no move since the open': 'sin movimiento desde la apertura',
    'no big gap': 'sin gran diferencia', 'Chance scores': 'Prob. de anotar', 'Missed last game': 'Faltó al último juego', 'none': 'ninguno', 'implied points': 'puntos implícitos',
    'needs #': 'necesita #', 'fair # / needs #': 'justa # / necesita #', 'line #': 'línea #', 'Per #': 'Por #', 'Chance over #': 'Prob. de Over #',
    'median # · average #': 'mediana # · promedio #', 'middle # of runs': '# central de las corridas', 'Desk · edge #': 'Mesa · ventaja #', '# vs books': '# vs casas',
    'Last # · over in #': 'Últimos # · over en #', 'Last # · under in #': 'Últimos # · under en #', 'across # books': 'en # casas', '# to win': '# a ganar',
    'Books # · our ratings #': 'Casas # · nuestros ratings #', 'was #': 'era #', 'hit #': 'acertó #', 'Said #': 'Dijo #', '# value': 'valor #', 'Edge #': 'Ventaja #',
    'As a chance · Over #': 'Como probabilidad · Over #', 'As a chance · Under #': 'Como probabilidad · Under #', 'Model said #, happened # of # times': 'El modelo dijo #, pasó # de # veces',
    'Edge # points. The bar is #.': 'Ventaja # puntos. El mínimo es #.', '# markets, likely range # to #': '# mercados, rango probable # a #',
    '# starters listed': '# titulares listados', '# starter listed': '# titular listado', '# games · # of snaps': '# juegos · # de los snaps', '# in · # out': '# dentro · # fuera',
    'Paused. The desk is not betting this league while its model is rechecked. Priced off the other books.': 'En pausa. La mesa no apuesta en esta liga mientras se revisa su modelo. Precio tomado de las otras casas.',
    'The desk is not betting the NFL while its model is rechecked. Priced off the other books and graded in the audit, not picked.': 'La mesa no apuesta en la NFL mientras se revisa su modelo. Precio tomado de las otras casas y calificado en la auditoría, sin picks.',
    'Anything that broke after the lines were pulled is not in this number.': 'Lo que haya pasado después de tomar las líneas no está en este número.',
    'A low line. One play either way decides it.': 'Una línea baja. Una sola jugada la decide.',
    'A retest changes nothing on the ticket. It says whether the bet still passes the desk\'s test at the latest prices.': 'Volver a probar no cambia nada en el boleto. Dice si la apuesta todavía pasa la prueba de la mesa con los precios más recientes.',
    'No book had this side at this pull, so it could not be retested.': 'Ninguna casa tenía este lado en esta consulta, así que no se pudo volver a probar.',
    'Smaller edge than a full play: the desk sized it down for that reason.': 'Ventaja menor que una jugada completa: por eso la mesa redujo el monto.',
    'He has cleared this number in only # of his last #.': 'Ha superado este número solo en # de sus últimos #.',
    'He has stayed under this number in only # of his last #.': 'Se ha quedado por debajo de este número solo en # de sus últimos #.',
    'You lay # to win #. A loss costs more than a win pays.': 'Arriesgas # para ganar #. Perder cuesta más de lo que paga ganar.',
    'An Over needs minutes and he is projected for #.': 'Un Over necesita minutos y se le proyectan #.',
    'His minutes have swung a lot over the last five games.': 'Sus minutos han variado mucho en los últimos cinco juegos.',
    'Open the case file: why the desk made this bet': 'Abrir el expediente: por qué la mesa hizo esta apuesta',
    /* board and filters */
    'War room': 'Sala de guerra', 'On the slate': 'En la cartelera', 'games': 'juegos', 'Scouted': 'Analizados', 'props priced by the model': 'props con precio del modelo',
    'Lines in': 'Líneas recibidas', 'book prices on file': 'precios de casas en archivo', 'On the board': 'En el tablero', 'after your filters': 'después de tus filtros',
    'Best grade': 'Mejor nota', 'Biggest number': 'Mayor número', 'Best of # books': 'Mejor de # casas', 'Prices at': 'Precios en', 'Game': 'Juego', 'Every game': 'Todos los juegos',
    'Clear': 'Borrar', 'Edges': 'Ventajas', 'Leans': 'Tendencias', 'Biggest gap': 'Mayor diferencia', 'Show # more of #': 'Mostrar # más de #', 'Show': 'Mostrar', 'No edge': 'Sin ventaja',
    /* stats */
    'Points': 'Puntos', 'Rebounds': 'Rebotes', 'Assists': 'Asistencias', 'Threes made': 'Triples', 'Passing yards': 'Yardas por pase', 'Receiving yards': 'Yardas por recepción',
    'Rushing yards': 'Yardas por tierra', 'Receptions': 'Recepciones', 'Pass attempts': 'Intentos de pase', 'Completions': 'Pases completos', 'Rush attempts': 'Acarreos',
    'Passing TDs': 'TD por pase', 'Anytime touchdown': 'Touchdown en cualquier momento', 'Receiving': 'Recepción', 'Rushing': 'Por tierra', 'Passing': 'Pase',
    /* parlay */
    'legs': 'selecciones', 'Up to # legs': 'Hasta # selecciones', 'Pack it': 'Armarlo', 'The ticket prints here': 'El boleto se imprime aquí', 'On the belt': 'En la banda',
    'Your price': 'Tu precio', 'optional, to see the edge at it': 'opcional, para ver la ventaja a ese precio', 'Pick your legs': 'Elige tus selecciones',
    'Game lines': 'Líneas de juego', 'Find a player': 'Busca un jugador',
    /* games */
    'Winners, this season': 'Ganadores, esta temporada', 'Spread, this season': 'Spread, esta temporada', 'Logged picks, to win': 'Picks registrados, a ganar',
    'Hard Rock price check.': 'Revisión de precios de Hard Rock.', '# units flat': '# unidades fijas', 'Closing line': 'Línea de cierre',
    'starts with the evening pull': 'empieza con la consulta de la tarde', 'The test': 'La prueba', 'Does the fair chance come true?': '¿Se cumple la probabilidad justa?',
    'Yesterday': 'Ayer', 'Today': 'Hoy', 'Tomorrow': 'Mañana', 'Tip-off': 'Salto inicial', 'Kickoff': 'Patada inicial', 'Weather': 'Clima', 'Wind # mph': 'Viento # mph',
    'Away': 'Visitante', 'Home': 'Local', 'Favourite': 'Favorito', 'Week': 'Semana', 'Week #': 'Semana #', 'week #': 'semana #', 'Round #': 'Ronda #', 'Round # ·': 'Ronda # ·',
    'Total # or less': 'Total # o menos', 'Winners': 'Ganadores', 'Totals': 'Totales', 'Spread, tested': 'Spread, probado', 'How it would have done': 'Cómo le habría ido',
    'What a move has meant': 'Qué ha significado un movimiento', 'How much to trust it.': 'Cuánto confiar en él.', 'Edge spots': 'Puntos con ventaja',
    'Yesterday, Today, Tomorrow · # games': 'Ayer, hoy, mañana · # juegos', 'Week # · # games': 'Semana # · # juegos', 'Week # finals': 'Finales de la semana #',
    /* research, sim, stress */
    'Film room': 'Sala de video', 'Alternate lines.': 'Líneas alternas.', 'Role matchups': 'Duelos por rol', 'Even': 'Parejo', 'Locked down': 'Cerrado',
    'Leans soft': 'Tiende a blando', 'Leans tough': 'Tiende a duro', 'Soft spot': 'Punto débil', 'Off bye': 'Tras descanso', 'Weight': 'Peso', 'Quarter': 'Cuarto',
    'Sheet # of #': 'Hoja # de #', 'Restart': 'Reiniciar', 'Margin, middle half': 'Margen, mitad central', 'Total, middle half': 'Total, mitad central', 'Wins': 'Gana',
    'Typical': 'Típico', 'Middle': 'Centro', 'Outliers': 'Atípicos', 'other ways it goes': 'otras formas en que sale', 'Box score of this run, live': 'Box score de esta corrida, en vivo',
    'How one run works': 'Cómo funciona una corrida', 'Where it starts': 'Dónde empieza', 'Ten thousand finishes': 'Diez mil finales', 'Wins it': 'Lo gana',
    'Projected score': 'Marcador proyectado', 'Total from the same inputs': 'Total con los mismos datos', 'Add the game to a parlay': 'Agregar el juego a un parlay',
    'Props, priced by the runs': 'Props, con precio según las corridas', 'Biggest lean': 'Mayor tendencia', 'Most likely over': 'Over más probable', 'Most likely under': 'Under más probable',
    'Build a parlay': 'Arma un parlay', 'Open the Parlay tab': 'Abrir la pestaña Parlay', 'How the script moves them': 'Cómo los mueve el guion',
    'The same runs, split by how the game went': 'Las mismas corridas, según cómo fue el juego', 'Stat': 'Estadística', 'Every run': 'Todas las corridas',
    'Did it earn its say?': '¿Se ganó su voto?', 'Tested on games it never saw': 'Probado en juegos que nunca vio', 'Pairs': 'Pares', 'Actual': 'Real',
    'Legs multiplied': 'Selecciones multiplicadas', 'Every pair tested': 'Todos los pares probados', 'Flip a switch to sit a player.': 'Mueve un interruptor para sentar a un jugador.',
    'Not in the lineup.': 'Fuera de la alineación.', 'Checked against history.': 'Comparado con el historial.', 'Every night.': 'Cada noche.', 'Every week.': 'Cada semana.',
    '# · The game': '# · El juego', '# · Ten thousand times': '# · Diez mil veces', '# · The minutes': '# · Los minutos', '# · The team\'s night': '# · La noche del equipo',
    '# · Deal it out': '# · A repartir', '# · The script': '# · El guion', '# · The touches': '# · Los toques', '# · The yards': '# · Las yardas',
    /* record: your book and the model */
    'Open exposure': 'Exposición abierta', 'Largest single game': 'Mayor en un solo juego', 'Limits': 'Límites', 'This device': 'Este dispositivo', 'Bankroll $': 'Banca $',
    'Kelly fraction': 'Fracción de Kelly', 'Tenth': 'Décimo', 'Half': 'Mitad', 'Default odds': 'Cuotas por defecto', 'How grading works.': 'Cómo se califica.',
    'Effects': 'Efectos', 'All effects': 'Todos los efectos', 'The # drop': 'La caída de #', 'Rooms': 'Salas', 'Tote board glass': 'Vidrio del tablero', 'Foil cards': 'Tarjetas metalizadas',
    'Paper tickets': 'Boletos de papel', 'Fire and frost': 'Fuego y escarcha', 'Press lever': 'Palanca de la prensa', 'Case unfold': 'Abrir el maletín',
    'Broadcast camera': 'Cámara de transmisión', 'Morning reveal': 'Revelación matutina', 'How the desk picks and stakes': 'Cómo elige y cuánto apuesta la mesa', "Tonight's card": 'La cartelera de hoy', 'Stress': 'Estrés', 'Book': 'Libro', 'Desk marks': 'Marcas de la mesa', 'Key #': 'Clave #', 'Use phone tilt': 'Usar la inclinación del teléfono', 'Replay last night': 'Repetir anoche',
    'Skip to the audit': 'Ir a la auditoría', 'Standing orders': 'Reglas fijas', 'Judge the desk by the closing line.': 'Juzga a la mesa por la línea de cierre.',
    'Pass most of the time.': 'Pasa la mayoría de las veces.', 'Sized stakes, no chasing.': 'Montos medidos, sin perseguir pérdidas.',
    'Paper until the record earns more.': 'En papel hasta que el récord se gane más.', 'A bankroll is money that can go to zero.': 'Una banca es dinero que puede llegar a cero.',
    'Tested': 'Probado', 'Avg miss': 'Error prom.', 'Last # avg miss': 'Error prom. últimos #', 'Better by': 'Mejor por', 'Graded lines': 'Líneas calificadas',
    'Proven:': 'Probado:', 'Not proven:': 'No probado:', 'Lineups:': 'Alineaciones:', 'Market check:': 'Revisión de mercado:', 'Blind spots:': 'Puntos ciegos:', 'Method:': 'Método:',
    'The tape': 'La cinta', 'One player': 'Un jugador', 'Three parts': 'Tres partes', 'Priced': 'Con precio', 'Every box score.': 'Cada box score.', 'Three parts.': 'Tres partes.',
    'One number.': 'Un número.', 'Every outcome': 'Cada resultado', 'at once.': 'a la vez.', '# · The tape': '# · La cinta', '# · One player': '# · Un jugador',
    '# · Three parts': '# · Tres partes', '# · Priced': '# · Con precio',
    /* v4.5.0 second pass: prices, later checks, the audit and the screen check */
    'Price': 'Precio', 'All': 'Todos', 'All # sides': 'Los # lados', 'Lean #': 'Tendencia #', '#D+ rest': '#D+ descanso', 'PAUSED': 'EN PAUSA', 'REPLACED': 'REEMPLAZADO',
    'YES': 'SÍ', 'Yes #': 'Sí #', 'Retest · evening pull, # PM': 'Nueva prueba · consulta de la tarde, # PM', 'Retest · lineups pull, # PM': 'Nueva prueba · consulta de alineaciones, # PM',
    'Any game on the slate, its lines and its props': 'Cualquier juego de la cartelera, sus líneas y sus props',
    'Follow the move, bet at the close': 'Sigue el movimiento, apuesta al cierre', 'Same side, at the opening number': 'Mismo lado, al número de apertura',
    'only if you had it before the move': 'solo si lo tenías antes del movimiento', 'Totals: follow the move at the close': 'Totales: sigue el movimiento al cierre',
    'Track record · tested before each game': 'Historial · probado antes de cada juego', '# breaks even at #': '# sale a mano con #',
    'Price before prediction.': 'El precio antes que la predicción.', 'The model, the books, and how much weight each has earned.': 'El modelo, las casas y cuánto peso se ha ganado cada uno.',
    'The model\'s say against the market': 'El voto del modelo frente al mercado', 'When the model says #, does it happen #?': 'Cuando el modelo dice #, ¿pasa #?',
    'Market for calibration chart': 'Mercado para el gráfico de calibración', 'What this audit does and does not prove.': 'Lo que esta auditoría prueba y lo que no.',
    'Why centring is needed:': 'Por qué hace falta centrar:', '# band held': 'Banda de # cumplida',
    'Screen check': 'Revisión de pantalla', 'Screen': 'Pantalla', 'Page': 'Página', 'Layout width': 'Ancho del diseño', 'Visible area': 'Área visible',
    'Side space, right': 'Espacio lateral, derecha', 'Side space, left': 'Espacio lateral, izquierda', 'Top / bottom space': 'Espacio arriba / abajo', 'Rail width': 'Ancho del riel',
    'Opened as': 'Abierto como', 'browser tab': 'pestaña del navegador', 'Side strip fix': 'Arreglo de la franja lateral', 'saved app only': 'solo app guardada',
    'Phone software': 'Software del teléfono', 'not reported': 'sin dato', 'Pixel ratio': 'Proporción de píxeles',
    'Free data covers these. They are the next build.': 'Los datos gratuitos cubren estos. Son la próxima versión.',
    'Not in this room yet, and what each would take': 'Aún no están en esta sala, y qué haría falta para cada uno',
    'Five steps, then the same five steps # more times': 'Cinco pasos, y luego los mismos cinco pasos # veces más',
    'Each line the books post, and how often the runs clear it': 'Cada línea que publican las casas, y con qué frecuencia la superan las corridas',
    'Blowout, #+': 'Paliza, #+', 'Close, # or less': 'Cerrado, # o menos', 'Close game, within #': 'Juego cerrado, dentro de #',
    'Starters sit late in these': 'En estos, los titulares se sientan al final', 'One score, # or less': 'Una anotación, # o menos', 'His side down #+': 'Su equipo abajo por #+',
    'His side up #+': 'Su equipo arriba por #+', 'The trailing side throws in these': 'En estos, el equipo que va abajo lanza más', '# of #, near the middle': '# de #, cerca del centro',
    'Two legs from the same game · how often both hit': 'Dos selecciones del mismo juego · con qué frecuencia aciertan ambas',
    'graded sides, # with a closing number': 'lados calificados, # con número de cierre', 'last # settled, NBA, #': 'últimos # resueltos, NBA, #', 'last # settled, NFL, #': 'últimos # resueltos, NFL, #',
    '# Hard Rock sides checked on this pull.': '# lados de Hard Rock revisados en esta consulta.', '## since ## · needs #': '## desde ## · necesita #', '## · needs #': '## · necesita #',
    'since #: ##': 'desde #: ##',
    /* v4.5.1 stage 2: the case file on each bet, the pass list, the later line check and the retest, sentence by sentence */
    'With the house cut taken out, those books make the Over # a # shot.': 'Sin la comisión de la casa, esas casas le dan al Over # una probabilidad de #.',
    'With the house cut taken out, those books make the Under # a # shot.': 'Sin la comisión de la casa, esas casas le dan al Under # una probabilidad de #.',
    'That # point gap is the price edge.': 'Esa diferencia de # puntos es la ventaja de precio.',
    'That is # per # minutes by its blend of this season and last.': 'Eso es # por cada # minutos según su mezcla de esta temporada y la anterior.',
    'That is # per # minutes by its blend of this season and last, built from the shots he takes and a steadied shooting percentage.': 'Eso es # por cada # minutos según su mezcla de esta temporada y la anterior, armado con los tiros que toma y un porcentaje de tiro estabilizado.',
    'He has drawn about # of the team\'s targets.': 'Ha recibido cerca del # de los targets del equipo.', 'He has taken about # of the carries.': 'Ha tomado cerca del # de los acarreos.',
    'Across tonight\'s slate the model ran # under the books, so its number is lifted to # before the two are compared.': 'En la cartelera de esta noche el modelo quedó # por debajo de las casas, así que su número se sube a # antes de compararlos.',
    'Across tonight\'s slate the model ran # over the books, so its number is trimmed to # before the two are compared.': 'En la cartelera de esta noche el modelo quedó # por encima de las casas, así que su número se recorta a # antes de compararlos.',
    'The other books imply #.': 'Las otras casas implican #.', 'The desk number is #: the market, moved # of the way toward the model.': 'El número de la mesa es #: el mercado, movido un # del camino hacia el modelo.',
    'Last five average # on # minutes a night.': 'Promedio de los últimos cinco: # en # minutos por noche.', 'Last five average #.': 'Promedio de los últimos cinco: #.',
    'Recent form backs the bet.': 'La forma reciente respalda la apuesta.', 'Recent form argues against it.': 'La forma reciente va en contra.',
    'This bet rests on the price and the projection, not on a streak.': 'Esta apuesta se apoya en el precio y la proyección, no en una racha.',
    'Recent form is close to a coin flip.': 'La forma reciente es casi un cara o cruz.',
    'At # the bet needs #.': 'A # la apuesta necesita #.', 'The desk makes it #.': 'La mesa le da #.',
    'Edge # points, worth # cents per dollar staked.': 'Ventaja de # puntos, que vale # centavos por dólar apostado.',
    'The model on its own is # points from the book.': 'El modelo por sí solo está a # puntos de la casa.', 'The hold starts at #.': 'La espera empieza en #.',
    'If something changed today that box scores do not show, this is the kind of bet it burns.': 'Si hoy cambió algo que los box scores no muestran, este es el tipo de apuesta que sale quemada.',
    'You lay # to win #.': 'Arriesgas # para ganar #.', 'A loss costs more than a win pays.': 'Perder cuesta más de lo que paga ganar.', 'A low line.': 'Una línea baja.',
    'One play either way decides it.': 'Una sola jugada la decide.', 'His targets have been uneven.': 'Sus targets han sido irregulares.', 'His carries have been uneven.': 'Sus acarreos han sido irregulares.',
    'Short history on file.': 'Poco historial en archivo.', 'Very little history on file.': 'Muy poco historial en archivo.', 'A lopsided spread can cut or pad volume.': 'Un spread disparejo puede recortar o inflar el volumen.',
    'New quarterback: the passing game is harder to read.': 'Quarterback nuevo: el juego aéreo es más difícil de leer.', 'A low count stat.': 'Una estadística de conteo bajo.', 'One play swings it.': 'Una jugada la cambia.',
    'A price play.': 'Una jugada de precio.', 'A model play.': 'Una jugada de modelo.', 'Price and model agree.': 'El precio y el modelo coinciden.', 'A thin one.': 'Una ajustada.',
    'A small price gap and a small model lean add up to just enough.': 'Una pequeña diferencia de precio y una pequeña inclinación del modelo suman lo justo.',
    'A market on trial: priced and graded in the audit, not picked until it has # graded sides and the weekly review adds it.': 'Un mercado a prueba: con precio y calificado en la auditoría, sin picks hasta que tenga # lados calificados y la revisión semanal lo agregue.',
    'No market check, no bet.': 'Sin revisión de mercado, no hay apuesta.', 'Listed questionable.': 'Aparece como dudoso.',
    'The desk does not bet a player whose status is open.': 'La mesa no apuesta a un jugador con estatus sin definir.', 'He has been out.': 'Ha estado fuera.',
    'His role on return is a guess.': 'Su rol al volver es una incógnita.', 'The model alone is # points from the book.': 'El modelo solo está a # puntos de la casa.',
    'A gap that wide is usually news the model has not seen, so it is held.': 'Una diferencia así de grande suele ser una noticia que el modelo no ha visto, así que queda en espera.',
    '# is outside the prices the desk plays (# to #).': '# está fuera de los precios que juega la mesa (# a #).', 'Only # games on file.': 'Solo # juegos en archivo.',
    'The desk wants #.': 'La mesa pide #.', 'Projected for # minutes.': 'Proyectado para # minutos.', 'Edge # points.': 'Ventaja de # puntos.', 'The bar is #.': 'El mínimo es #.',
    'A lean needs #.': 'Una tendencia necesita #.', 'The edge clears, but after the confidence haircut the expected value falls short.': 'La ventaja alcanza, pero tras el recorte por confianza el valor esperado se queda corto.',
    'It cleared every test.': 'Pasó todas las pruebas.', 'The desk already had this player, two bets in this game, or three for the day.': 'La mesa ya tenía a este jugador, dos apuestas en este juego o tres en el día.',
    'ON TRIAL': 'A PRUEBA', 'NO SECOND BOOK': 'SIN SEGUNDA CASA', 'QUESTIONABLE': 'DUDOSO', 'ROLE UNKNOWN': 'ROL INCIERTO', 'HOLD: NEWS?': 'ESPERA: ¿NOTICIA?', 'PRICE': 'PRECIO',
    'THIN FILE': 'POCO HISTORIAL', 'MINUTES': 'MINUTOS', 'THIN EDGE': 'VENTAJA CORTA', 'HAIRCUT': 'RECORTE', 'CAP': 'TOPE',
    'The desk holds {}.': 'La mesa tiene {}.', 'Then # books made this a {} shot.': 'Luego # casas le dieron una probabilidad de {}.', 'Line value {}.': 'Valor de línea {}.',
    'The later line beat the desk.': 'La línea posterior le ganó a la mesa.', 'One bet proves nothing; the average over many does.': 'Una apuesta no prueba nada; el promedio de muchas sí.',
    'The desk beat the later line.': 'La mesa le ganó a la línea posterior.',
    'This is the last pull before tip (the # PM evening pass), not the final closing number.': 'Esta es la última consulta antes del salto inicial (el pase de la tarde de las # PM), no el número final de cierre.',
    'The desk makes that a {} shot, edge {}.': 'La mesa le da una probabilidad de {}, ventaja {}.', 'A retest changes nothing on the ticket.': 'Volver a probar no cambia nada en el boleto.',
    'It says whether the bet still passes the desk\'s test at the latest prices.': 'Dice si la apuesta todavía pasa la prueba de la mesa con los precios más recientes.',
    'An alternate line: the later price is tracked on the main line only.': 'Una línea alterna: el precio posterior se sigue solo en la línea principal.',
    'Still clears.': 'Todavía pasa.', 'Still clears at the latest prices': 'Todavía pasa con los precios más recientes', 'No line to test it against': 'Sin línea para probarla',
    'This bet was logged before the desk kept case files.': 'Esta apuesta se registró antes de que la mesa llevara expedientes.',
    /* the Desk's own paragraphs */
    'Logged before tip at the best price among seven sportsbooks (Hard Rock only before Nov #) and graded from the box score.': 'Registrado antes del salto inicial al mejor precio entre siete casas de apuestas (solo Hard Rock antes del # de nov) y calificado con el box score.',
    'Logged before kickoff at the best price among seven sportsbooks (Hard Rock only before Nov #) and graded from the box score.': 'Registrado antes de la patada inicial al mejor precio entre siete casas de apuestas (solo Hard Rock antes del # de nov) y calificado con el box score.',
    'Two lanes.': 'Dos carriles.',
    '{} need two other books quoting the same prop, an edge of # points after the market check, and no open question about the player.': '{} necesitan otras dos casas que coticen el mismo prop, una ventaja de # puntos después de la revisión de mercado y ninguna duda abierta sobre el jugador.',
    '{} are outcomes the other books rate at least # likely (main or alternate line), that the model agrees with on its own, at a price no worse than that fair chance: heavy prices are fine, overpaying is not.': '{} son resultados a los que las otras casas les dan al menos # de probabilidad (línea principal o alterna), con los que el modelo coincide por su cuenta, a un precio no peor que esa probabilidad justa: los precios pesados valen, pagar de más no.',
    'Up to three a league a day, kept on their own record.': 'Hasta tres por liga al día, con su propio récord.', '{}: one unit is # and each lane has #.': '{}: una unidad es # y cada carril tiene #.',
    'Edge plays: AAA #½ units, AA #, A ¾, BBB ½, plus ½ on the day\'s best bet.': 'Jugadas con ventaja: AAA #½ unidades, AA #, A ¾, BBB ½, más ½ en la mejor apuesta del día.',
    'Confident plays: ½ to # units, more when the price beats the books\' fair chance by more and the books rate it more likely.': 'Jugadas de confianza: de ½ a # unidades, más cuando el precio supera por más la probabilidad justa de las casas y las casas lo ven más probable.',
    'If the lanes log fewer than two bets, the best remaining positive sides go on as {} at a quarter unit; nothing below break-even is ever bet.': 'Si los carriles registran menos de dos apuestas, los mejores lados positivos que queden entran como {} a un cuarto de unidad; nunca se apuesta nada por debajo del punto de equilibrio.',
    'No bet over # units, no day over #.': 'Ninguna apuesta de más de # unidades, ningún día de más de #.',
    'About # PM an {} reprices the games still to come with fresh lines and injuries, under the same rules; it never adds a second ticket on a player and never changes a midday ticket.': 'Hacia las # PM un {} vuelve a poner precio a los juegos que faltan con líneas y lesiones frescas, bajo las mismas reglas; nunca agrega un segundo boleto sobre un jugador y nunca cambia un boleto del mediodía.',
    'Before centring, the model ran # to # percent under the books.': 'Antes de centrar, el modelo quedó entre # y # por ciento por debajo de las casas.',
    'Before centring, the model ran # to # percent over the books.': 'Antes de centrar, el modelo quedó entre # y # por ciento por encima de las casas.',
    'A hit rate needs a few hundred bets before it says much.': 'Una tasa de acierto necesita unos cientos de apuestas antes de decir mucho.',
    'Over a week or two, luck is most of the number.': 'En una o dos semanas, la suerte es casi todo el número.', 'The closing line column will say something sooner.': 'La columna de línea de cierre dirá algo antes.',
    'A heavy price: one loss costs more than one win pays, so the record has to stay high to break even.': 'Un precio pesado: una derrota cuesta más de lo que paga una victoria, así que el récord tiene que mantenerse alto para salir a mano.',
    'Fair chance # against # needed: # points, worth # cents a dollar on the books\' own numbers.': 'Probabilidad justa de # frente al # necesario: # puntos, que valen # centavos por dólar según los números de las propias casas.',
    'Confident is not certain.': 'Confianza no es certeza.', 'An early exit, foul trouble or a blowout sinks a play like this.': 'Una salida temprana, problemas de faltas o una paliza hunden una jugada así.',
    'The chance comes from the other books.': 'La probabilidad viene de las otras casas.', 'If they are all wrong the same way, so is this.': 'Si todas se equivocan igual, esta también.',
    'The model on its own projects # after centring, which makes it #.': 'El modelo por sí solo proyecta # después de centrar, lo que da #.', 'It agrees.': 'Coincide.',
    'It says whether the bet still passes the desk\'s test at the latest prices; at the # PM pull it still cleared.': 'Dice si la apuesta todavía pasa la prueba de la mesa con los precios más recientes; en la consulta de las # PM todavía pasaba.',
    'It says whether the bet still passes the desk\'s test at the latest prices; at the # PM pull it did not clear.': 'Dice si la apuesta todavía pasa la prueba de la mesa con los precios más recientes; en la consulta de las # PM no pasó.',
    'It says whether the bet still passes the desk\'s test at the latest prices; at the # PM pull it had no line.': 'Dice si la apuesta todavía pasa la prueba de la mesa con los precios más recientes; en la consulta de las # PM no había línea.',
    'On that number the over # lands # of the time, after # points off for an early exit.': 'Con ese número el over # sale el # de las veces, tras quitar # puntos por una salida temprana.',
    'On that number the under # lands # of the time, after # points off for an early exit.': 'Con ese número el under # sale el # de las veces, tras quitar # puntos por una salida temprana.',
    'the closest calls from ### and the test each one failed': 'los casos más cerrados del ### y la prueba que falló cada uno',
    'Later line check · # PM ET, # min before tip': 'Revisión posterior de línea · # PM ET, # min antes del salto inicial',
    'Later line check · # PM ET, # min before kickoff': 'Revisión posterior de línea · # PM ET, # min antes de la patada inicial',
    'The next daily run posts the card here.': 'La próxima corrida diaria publica la cartelera aquí.', 'A night with no bet is a normal night.': 'Una noche sin apuesta es una noche normal.',
    /* v4.5.2 stage 3: the explanations on Games, Research, Sim, Stress test, Parlay and the Record pages */
    "Every Hard Rock moneyline, spread and total, ranked by estimated return against the fair price the rest of the market implies (up to # other sources on this pull).": "Cada moneyline, spread y total de Hard Rock, ordenado por retorno estimado frente al precio justo que implica el resto del mercado (hasta # fuentes más en esta consulta).",
    "A side is logged at # to # when # or more other sources price it and Pinnacle does not disagree.": "Un lado se registra entre # y # cuando # o más fuentes le ponen precio y Pinnacle no lo contradice.",
    "A wider gap is held: it is usually news or a stale number.": "Una diferencia mayor queda en espera: suele ser una noticia o un número viejo.",
    "Nothing here is bet until # graded sides have beaten the closing line by more than luck would.": "Aquí no se apuesta nada hasta que # lados calificados le hayan ganado a la línea de cierre por más de lo que daría la suerte.",
    "Built to hit more often, not to pay more.": "Hecho para acertar más seguido, no para pagar más.",
    "One side a game at most, kept apart from the #-side test.": "Un lado por juego como máximo, aparte de la prueba de # lados.",
    "Record ##, # units flat, # open.": "Récord ##, # unidades fijas, # abiertas.",
    "One loss at a heavy price takes back several wins.": "Una derrota a un precio pesado se lleva varias victorias.",
    "# graded Hard Rock markets, both leagues, the favoured side of each counted once.": "# mercados de Hard Rock calificados, ambas ligas, contando una vez el lado favorito de cada uno.",
    "Small counts swing a lot: read a band once it has # or more.": "Las cuentas pequeñas varían mucho: lee una banda cuando tenga # o más.",
    "Most likely · # or better to win, value # or more": "Más probable · # o mejor a ganar, valor de # o más",
    "Ranked board · ### # ET · # logged of #": "Tablero por rango · ### # ET · # registrados de #",
    "Our ratings # · # vs # · no tested edge": "Nuestros ratings # · # vs # · sin ventaja probada",
    "Our ratings # · # vs # (consensus #) · no tested edge": "Nuestros ratings # · # vs # (consenso #) · sin ventaja probada",
    "Our ratings # · # vs # (consensus #) · unders went ## outdoors in #+ mph wind": "Nuestros ratings # · # vs # (consenso #) · los unders van ## al aire libre con viento de #+ mph",
    "is the share of # runs that went over the line.": "es la parte de las # corridas que pasó la línea.",
    "{} is the desk's own number for that player priced on his own, the way the Board prices it.": "{} es el número propio de la mesa para ese jugador con precio por separado, como lo hace el Tablero.",
    "{} is the no-vig chance from the books quoting the same line.": "{} es la probabilidad sin comisión de las casas que cotizan la misma línea.",
    "{} is sim minus books.": "{} es la sim menos las casas.",
    "Open a card for his range and to add a leg to a parlay.": "Abre una tarjeta para ver su rango y agregar una selección a un parlay.",
    "Display only: the desk's bets still come from its own rules.": "Solo para mostrar: las apuestas de la mesa siguen saliendo de sus propias reglas.",
    "The desk's own number for every player: the model, centred on the books for the slate and blended with each player's line at the weight the desk has learned.": "El número propio de la mesa para cada jugador: el modelo, centrado en las casas para la cartelera y mezclado con la línea de cada jugador según el peso que la mesa ha aprendido.",
    "Players with a points line keep it; the rest of the rotation shares what is left of the books' team total.": "Los jugadores con línea de puntos la conservan; el resto de la rotación se reparte lo que queda del total de equipo de las casas.",
    "Who plays comes from the injury report and, once the league posts them in the evening, tonight's starting fives: a player moved into the five gets about # more minutes, one moved out about # fewer, and the replay tips off with that five.": "Quién juega sale del reporte de lesiones y, cuando la liga los publica en la tarde, de los quintetos titulares de esta noche: un jugador que entra al quinteto recibe unos # minutos más, uno que sale unos # menos, y la repetición arranca con ese quinteto.",
    "Known weak spots: catches and the run game test about level with the desk, not better.": "Puntos débiles conocidos: las recepciones y el juego terrestre salen más o menos a la par de la mesa, no mejor.",
    "The replay is built from real plays (down, distance, field position and the call on each snap from ##), and every carry, catch and touchdown in it is the run's.": "La repetición se arma con jugadas reales (down, distancia, posición de campo y la jugada pedida en cada snap de ##), y cada acarreo, recepción y touchdown en ella es de la corrida.",
    "The replay above is one run drawn out play by play, starting on the run nearest the middle; Outliers holds the other ways the game breaks, each with how often it happened.": "La repetición de arriba es una corrida mostrada jugada por jugada, empezando por la corrida más cercana al centro; Atípicos guarda las otras formas en que se rompe el juego, cada una con su frecuencia.",
    "The numbers below are all of the runs.": "Los números de abajo son de todas las corridas.",
    "Every game on the slate, its lines and its props, now has a tab of its own, with the press that packs them into a ticket.": "Cada juego de la cartelera, sus líneas y sus props, ahora tiene su propia pestaña, con la prensa que los arma en un boleto.",
    "The legs you add on this page go on the same slip.": "Las selecciones que agregues en esta página van al mismo boleto.",
    "Known weak spot: it is still a touch worse than the desk on threes, and teammates' assists still compete a little.": "Punto débil conocido: todavía sale un poco peor que la mesa en triples, y las asistencias de compañeros todavía compiten un poco.",
    "Plus is better.": "Más es mejor.",
    "Prop by prop the sim lands about level with the desk's own curve, better on the quarterback's attempts, completions and yards and on receiving yards, about even on catches and the run game.": "Prop por prop la sim queda más o menos a la par de la curva de la mesa, mejor en intentos, pases completos y yardas del quarterback y en yardas por recepción, y pareja en recepciones y juego terrestre.",
    "Level is the expected result: the averages are the same model's. \"Was\" is v# on the same games, before the v# fixes.": "A la par es el resultado esperado: los promedios son del mismo modelo. \"Era\" es la v# en los mismos juegos, antes de los arreglos de la v#.",
    "Draw pass attempts and carries around the team's projection, deal targets by target share and carries by carry share, and each target becomes a catch at the player's catch rate.": "Se sortean intentos de pase y acarreos alrededor de la proyección del equipo, se reparten los targets según la parte de targets y los acarreos según la parte de acarreos, y cada target se vuelve recepción según la tasa de recepción del jugador.",
    "The starter's share of the dropbacks is itself uncertain: about one start in twenty he leaves early and the backup finishes.": "La parte del titular en las jugadas de pase también es incierta: más o menos en una de cada veinte aperturas sale temprano y termina el suplente.",
    "Fitted on ##; scored on # games from Jan #, # to now that it never saw, against pricing each prop on its own at the same projection.": "Ajustado con ##; evaluado en # juegos desde el # de ene de # hasta hoy que nunca vio, frente a poner precio a cada prop por separado con la misma proyección.",
    "Fitted on ##; scored on # games from # and # that it never saw, against pricing each prop on its own at the same projection.": "Ajustado con ##; evaluado en # juegos de # y # que nunca vio, frente a poner precio a cada prop por separado con la misma proyección.",
    "Inputs: the closing spread and total.": "Datos de entrada: el spread y el total de cierre.",
    "Display and tracking only: it gets a say in the desk's prices only if the weekly review finds it beating them on #+ graded props.": "Solo para mostrar y dar seguimiento: tendrá voto en los precios de la mesa solo si la revisión semanal encuentra que les gana en #+ props calificados.",
    "Prop by prop the sim lands about level with the desk's own curve, better on points and assists, about even on rebounds, and still a touch worse on threes.": "Prop por prop la sim queda más o menos a la par de la curva de la mesa, mejor en puntos y asistencias, pareja en rebotes y todavía un poco peor en triples.",
    "Every catch and every carry is a real one from ## play-by-play (receivers, tight ends and backs each from their own), scaled to the player's yards per touch and to how well the offence played in that run.": "Cada recepción y cada acarreo es uno real del jugada por jugada de ## (receptores, alas cerradas y corredores, cada uno de los suyos), ajustado a las yardas por toque del jugador y a qué tan bien jugó la ofensiva en esa corrida.",
    "The quarterback's yards are his receivers' yards; touchdowns follow the points.": "Las yardas del quarterback son las de sus receptores; los touchdowns siguen a los puntos.",
    "Hand the team's threes, other points, boards and assists to the players by projection times minutes, with a random share so anyone can have a big or quiet night.": "Se reparten los triples, los demás puntos, los rebotes y las asistencias del equipo entre los jugadores según proyección por minutos, con una parte al azar para que cualquiera pueda tener una noche grande o tranquila.",
    "A player's points are # x his threes plus his share of the rest, so the players always add up to the score.": "Los puntos de un jugador son # x sus triples más su parte del resto, así que los jugadores siempre suman el marcador.",
    "One of the # runs, played out.": "Una de las # corridas, jugada completa.",
    "The players, minutes and final numbers are that run's; the order of the plays is drawn to fit them: downs, field position and the call on each snap follow real ## football, and every carry, catch and score is the run's.": "Los jugadores, los minutos y los números finales son de esa corrida; el orden de las jugadas se sortea para que encaje: los downs, la posición de campo y la jugada pedida en cada snap siguen el fútbol americano real de ##, y cada acarreo, recepción y anotación es de la corrida.",
    "The players, minutes and final numbers are that run's; the order of the plays is drawn to fit them.": "Los jugadores, los minutos y los números finales son de esa corrida; el orden de las jugadas se sortea para que encaje.",
    "graded props.": "props calificados.",
    "Brier score, lower is better: sim {}, model alone {}, books {} (on the # with a books price).": "Puntaje Brier, menor es mejor: sim {}, solo el modelo {}, casas {} (en los # con precio de casas).",
    "Move each player's minutes by how lopsided this run is: a #-minute star plays about # less in a #-point game, the end of the bench about # more.": "Se mueven los minutos de cada jugador según qué tan dispareja sea la corrida: una estrella de # minutos juega unos # menos en un juego de # puntos, el fondo de la banca unos # más.",
    "Add his own night-to-night swing, then keep the team to #.": "Se suma su propia variación de una noche a otra y luego se mantiene al equipo en #.",
    "Threes, rebounds and assists follow the team's points: a hot shooting night brings more threes and more assists, a cold one fewer.": "Los triples, rebotes y asistencias siguen a los puntos del equipo: una noche caliente de tiro trae más triples y más asistencias, una fría menos.",
    "Fitted on ## box scores, with no shrink on threes or assists (v#).": "Ajustado con box scores de ##, sin reducción en triples ni asistencias (v#).",
    "Draw the final margin and total around the books' spread and total.": "Se sortean el margen final y el total alrededor del spread y el total de las casas.",
    "Draw the final margin and total around the books' spread and total (the closing line misses by about # points either way).": "Se sortean el margen final y el total alrededor del spread y el total de las casas (la línea de cierre falla por unos # puntos hacia cualquier lado).",
    "The spread of misses (about # points on the margin, # on the total) is what the closing line actually missed by last season.": "La dispersión de los errores (unos # puntos en el margen, # en el total) es lo que de verdad falló la línea de cierre la temporada pasada.",
    "In a blowout the stars sit for the fourth quarter and the bench plays it out.": "En una paliza las estrellas se sientan en el último cuarto y la banca lo termina.",
    "A player-by-player price cannot see that; the runs can, because every player in a run lives through the same game.": "Un precio jugador por jugador no puede ver eso; las corridas sí, porque todos los jugadores de una corrida viven el mismo juego.",
    "Over % is the share of runs that cleared the line.": "Over % es la parte de las corridas que superó la línea.",
    "A parlay is the share of runs where every leg hit, which is why a quarterback and his own receiver price far above the two legs multiplied.": "Un parlay es la parte de las corridas en que acertaron todas las selecciones, y por eso un quarterback con su propio receptor tiene un precio muy por encima de las dos selecciones multiplicadas.",
    "A parlay is the share of runs where every leg hit, so legs that move together get credit for it.": "Un parlay es la parte de las corridas en que acertaron todas las selecciones, así que las selecciones que se mueven juntas reciben crédito por ello.",
    "Multiplying two legs assumes they have nothing to do with each other; a scorer and his team winning, or his points and rebounds, hit together far more often than that, and the runs see it.": "Multiplicar dos selecciones supone que no tienen nada que ver una con otra; un anotador y la victoria de su equipo, o sus puntos y rebotes, aciertan juntos mucho más seguido que eso, y las corridas lo ven.",
    "Multiplying two legs assumes they have nothing to do with each other; a quarterback and his own receiver hit together far more often than that, and the runs see it.": "Multiplicar dos selecciones supone que no tienen nada que ver una con otra; un quarterback y su propio receptor aciertan juntos mucho más seguido que eso, y las corridas lo ven.",
    "The desk's own number for every player: team volume times his share times his efficiency, centred on the books for the slate and blended with his lines at the weight the desk has learned.": "El número propio de la mesa para cada jugador: volumen del equipo por su parte por su eficiencia, centrado en las casas para la cartelera y mezclado con sus líneas según el peso que la mesa ha aprendido.",
    "A side that falls behind throws more and runs less, so a quarterback's yards climb when his side trails and a lead back's carries climb when it is ahead.": "Un equipo que va abajo lanza más y corre menos, así que las yardas de un quarterback suben cuando su equipo pierde y los acarreos del corredor principal suben cuando va ganando.",
    "A side that ends up behind its spread throws more and runs less: about # more passes and # fewer carries for every point it trails by.": "Un equipo que termina por debajo de su spread lanza más y corre menos: unos # pases más y # acarreos menos por cada punto que va abajo.",
    "Fitted on ##.": "Ajustado con ##.",
    "One prop at a time · CRPS gain over pricing each prop alone": "Un prop a la vez · mejora de CRPS frente a poner precio a cada prop por separado",
    "# of runs end within # points of this margin.": "El # de las corridas termina a # puntos o menos de este margen.",
    "The most typical run on the board.": "La corrida más típica del tablero.",
    "Same player, two stats (say points and rebounds)": "Mismo jugador, dos estadísticas (por ejemplo puntos y rebotes)",
    "Points over and the game goes over": "Over de puntos y el juego se va al over",
    "Points for a player on each side": "Puntos de un jugador de cada lado",
    "Points over and his team wins": "Over de puntos y gana su equipo",
    "rusher over + his team wins": "over del corredor + gana su equipo",
    "Rebounds, one on each side": "Rebotes, uno de cada lado",
    "Assists, one on each side": "Asistencias, uno de cada lado",
    "two receivers, same team": "dos receptores, mismo equipo",
    "QB over + his team wins": "over del QB + gana su equipo",
    "QB + his receiver": "QB + su receptor",
    "QB + his rusher": "QB + su corredor",
    "both QBs": "ambos QB",
    "Two teammates' assists": "Asistencias de dos compañeros",
    "Two teammates' points": "Puntos de dos compañeros",
    "Two teammates' rebounds": "Rebotes de dos compañeros",
    "Every game from # on was priced using only what was known before it, then checked against the closing line.": "A cada juego desde # se le puso precio usando solo lo que se sabía antes, y luego se comparó con la línea de cierre.",
    "Winners: the line's favourite won #, our ratings #, and mixing our ratings into the line made it worse at every weight, so the projected score and the winner now follow the line.": "Ganadores: el favorito de la línea ganó #, nuestros ratings #, y mezclar nuestros ratings con la línea la empeoró con cualquier peso, así que el marcador proyectado y el ganador ahora siguen la línea.",
    "Spread: our ratings went ## (#), a coin flip; adding rest, division games, home underdogs, quarterback changes and recent form did not change that.": "Spread: nuestros ratings van ## (#), un cara o cruz; agregar descanso, juegos divisionales, locales no favoritos, cambios de quarterback y forma reciente no lo cambió.",
    "Only the Edge spots, #+ points off the line, have cleared #: ## (#), on a sample small enough to be luck.": "Solo los puntos con ventaja, a #+ puntos de la línea, han superado #: ## (#), con una muestra tan pequeña que puede ser suerte.",
    "Totals: ##, weather included.": "Totales: ##, clima incluido.",
    "Moneylines: backing every price our ratings liked lost # a bet.": "Moneylines: apostar a cada precio que les gustaba a nuestros ratings perdió # por apuesta.",
    "These are tracked, not staked.": "Se les da seguimiento, no se apuestan.",
    "Last season and this one were priced game by game and checked against DraftKings' closing numbers (# games with a line).": "A la temporada pasada y a esta se les puso precio juego por juego y se compararon con los números de cierre de DraftKings (# juegos con línea).",
    "Winners: the line's favourite won #, our ratings #.": "Ganadores: el favorito de la línea ganó #, nuestros ratings #.",
    "Spread: our ratings went ## (#), below a coin flip, so NBA spreads carry no Edge or Lean tag.": "Spread: nuestros ratings van ## (#), por debajo de un cara o cruz, así que los spreads de NBA no llevan etiqueta de ventaja ni de tendencia.",
    "Totals ##.": "Totales ##.",
    "The books know who is injured or resting; our ratings do not.": "Las casas saben quién está lesionado o descansando; nuestros ratings no.",
    "Projections follow the line when there is one.": "Las proyecciones siguen la línea cuando la hay.",
    "Opening and closing numbers and nfelo's line come from nfelo's public game file.": "Los números de apertura y cierre y la línea de nfelo salen del archivo público de juegos de nfelo.",
    "Its record at the opener is flattered by news that lands after the opener (a quarterback ruled out, for one), so the page logs its side each week and grades it at the line on the day.": "Su récord en la apertura sale favorecido por noticias que llegan después de la apertura (un quarterback descartado, por ejemplo), así que la página registra su lado cada semana y lo califica con la línea del día.",
    "Wind is the speed recorded at the game; the note on a card uses the forecast.": "El viento es la velocidad registrada en el juego; la nota de una tarjeta usa el pronóstico.",
    "# of spreads move between the open and the close, by # points on average.": "El # de los spreads se mueve entre la apertura y el cierre, # puntos en promedio.",
    "The dashed mark is #, break-even at #.": "La marca punteada es #, el punto de equilibrio con #.",
    "Opening and closing numbers are DraftKings' as ESPN lists them on each finished game.": "Los números de apertura y cierre son los de DraftKings según los lista ESPN en cada juego terminado.",
    "Every spread, our ratings against the line: ## (#), above # in # of # seasons.": "Cada spread, nuestros ratings contra la línea: ## (#), por encima de # en # de # temporadas.",
    "Edge spots (#+ points off the line): ## (#), above # in # of # seasons.": "Puntos con ventaja (a #+ puntos de la línea): ## (#), por encima de # en # de # temporadas.",
    "Hit rates cover every market the books quote, trends by split cover home and away, rest and opponent strength, and market grades compare all seven books each day.": "Las tasas de acierto cubren cada mercado que cotizan las casas, las tendencias por situación cubren local y visitante, descanso y fuerza del rival, y las notas de mercado comparan las siete casas cada día.",
    "Alternate lines (the ladder of #+, #+, #+) are not in the daily pull yet; adding them costs about four times the credits.": "Las líneas alternas (la escalera de #+, #+, #+) todavía no están en la consulta diaria; agregarlas cuesta unas cuatro veces más créditos.",
    "Big figure: his average a game this season.": "Número grande: su promedio por juego esta temporada.",
    "Under it: what this defense has allowed a game to whoever filled his role, with its rank (# allows the most, so a low rank with an up arrow is soft).": "Debajo: lo que esta defensa ha permitido por juego a quien ocupó su rol, con su puesto (el # permite más, así que un puesto bajo con flecha hacia arriba es blando).",
    "The gauge compares the yards this defense allows his role with the league: right and green is a soft spot, left and red is locked down.": "El medidor compara las yardas que esta defensa permite a su rol con las de la liga: a la derecha y en verde es un punto débil, a la izquierda y en rojo está cerrado.",
    "Receiver and tight end roles follow snaps, back roles follow carries and targets, over the last five games.": "Los roles de receptor y ala cerrada siguen los snaps, los de corredor siguen acarreos y targets, en los últimos cinco juegos.",
    "An underlined name opens his credit memo.": "Un nombre subrayado abre su memo.",
    "Tap a game to open it.": "Toca un juego para abrirlo.",
    "Pace is possessions a game from the box score.": "El ritmo son las posesiones por juego según el box score.",
    "Defense by position is what each defense gives up a game to guards, forwards and centers this season against the league average, and its rank (## gives up the most; green is a top# soft spot, red a bottom# tough one).": "Defensa por posición es lo que cada defensa permite por juego a guardias, aleros y centros esta temporada frente al promedio de la liga, y su puesto (## permite más; verde es un punto débil del top#, rojo uno duro de los últimos#).",
    "Under each game, the softest spot each offense gets tonight.": "Debajo de cada juego, el punto más débil que le toca a cada ofensiva esta noche.",
    "Minutes: the desk's projection, last five (L#) and season.": "Minutos: la proyección de la mesa, últimos cinco (L#) y temporada.",
    "Through ###.": "Hasta ###.",
    "Hand-charted data that is sold to teams and media.": "Datos registrados a mano que se venden a equipos y medios.",
    "No source at a consumer price carries it for the season in progress.": "Ninguna fuente a precio de consumidor los tiene para la temporada en curso.",
    "The Trenches sheet holds the closest free stand-in.": "La hoja de Trincheras tiene el sustituto gratuito más cercano.",
    "Context for reading a price.": "Contexto para leer un precio.",
    "Nothing in this room changes what the desk picks.": "Nada en esta sala cambia lo que elige la mesa.",
    "Context for reading a price. Nothing in this room changes what the desk picks.": "Contexto para leer un precio. Nada en esta sala cambia lo que elige la mesa.",
    "Each leg shows the share of runs it hit in and the books' price where there is one (moneylines are the consensus, spreads and totals the standard #).": "Cada selección muestra la parte de las corridas en que acertó y el precio de las casas cuando lo hay (los moneylines son el consenso; los spreads y totales, el estándar de #).",
    "Legs from one game are priced together from that game's runs; legs from different games are multiplied.": "A las selecciones de un mismo juego se les pone precio juntas con las corridas de ese juego; las de juegos distintos se multiplican.",
    "Legs from one game are priced together from that game's # runs; legs from different games are multiplied": "A las selecciones de un mismo juego se les pone precio juntas con las # corridas de ese juego; las de juegos distintos se multiplican",
    "Nothing on the belt yet.": "Todavía no hay nada en la banda.",
    "Pick legs from the list below: a team to win, a spread, a total or a player's line.": "Elige selecciones de la lista de abajo: un equipo a ganar, un spread, un total o la línea de un jugador.",
    "the daily run reads the injury report and the books.": "la corrida diaria lee el reporte de lesiones y las casas.",
    "A player ruled out sits, a player the books are quoting plays, and the book's passing line names the quarterback.": "Un jugador descartado se sienta, un jugador que las casas cotizan juega, y la línea de pase de la casa define al quarterback.",
    "News after the run is not seen.": "Las noticias posteriores a la corrida no se ven.",
    "Use Stress test when it breaks.": "Usa la Prueba de estrés cuando eso pase.",
    "Fit on the # and # seasons, scored on # and # games it never saw, including games a player was on the field with no stat line.": "Ajustado con las temporadas # y #, evaluado en juegos de # y # que nunca vio, incluidos juegos en que un jugador estuvo en el campo sin estadísticas.",
    "These scores know who played each week, so they run a little better than live.": "Estas evaluaciones saben quién jugó cada semana, así que salen un poco mejor que en vivo.",
    "The game spread and total in them are closing numbers; swapped for the openers the miss rises # to # by market, and the desk picks in between.": "El spread y el total del juego en ellas son números de cierre; cambiados por los de apertura el error sube de # a # según el mercado, y la mesa elige entre uno y otro.",
    "Every projection in the test used only games played before it.": "Cada proyección de la prueba usó solo juegos jugados antes.",
    "Data through # Week #.": "Datos hasta la semana #2 de #1.",
    "Data through ###.": "Datos hasta ###.",
    "The desk number is the other books' number, moved this share of the way toward the model.": "El número de la mesa es el de las otras casas, movido esta parte del camino hacia el modelo.",
    "The share is relearned from every graded line, so a market the model reads well earns more say.": "La parte se vuelve a aprender con cada línea calificada, así que un mercado que el modelo lee bien gana más voto.",
    "Avg miss is the average gap between projection and result.": "El error promedio es la distancia media entre la proyección y el resultado.",
    "The comparison is the simplest thing a bettor does by hand: the player's last five game average.": "La comparación es lo más simple que un apostador hace a mano: el promedio de los últimos cinco juegos del jugador.",
    "profit.": "ganancia.",
    "Beating a simple average is easier than beating a sportsbook.": "Ganarle a un promedio simple es más fácil que ganarle a una casa de apuestas.",
    "The desk record and the closing line column are that test, and they are young.": "El récord de la mesa y la columna de línea de cierre son esa prueba, y son recientes.",
    "desk odds blend the model with what three other books imply, and the model is centred on the market each slate so a general lean cannot create bets.": "las cuotas de la mesa mezclan el modelo con lo que implican otras tres casas, y el modelo se centra en el mercado en cada cartelera para que una inclinación general no pueda crear apuestas.",
    "Fit on the ## season, scored on ## and ## games it never saw.": "Ajustado con la temporada ##, evaluado en juegos de ## y ## que nunca vio.",
    "These scores know who played each night; replayed with only the noon injury report, the points miss was # against # here and minutes # against #.": "Estas evaluaciones saben quién jugó cada noche; repetidas solo con el reporte de lesiones del mediodía, el error en puntos fue # frente a # aquí y en minutos # frente a #.",
    "minutes times per minute rate (points and threes built from shots taken and a steadied shooting percentage since v#), with team minutes forced to # and each stat pulled toward what this team and opponent allow.": "minutos por tasa por minuto (puntos y triples armados con los tiros tomados y un porcentaje de tiro estabilizado desde la v#), con los minutos del equipo fijados en # y cada estadística acercada a lo que permiten este equipo y el rival.",
    "A negative binomial curve around each projection prices any line.": "Una curva binomial negativa alrededor de cada proyección le pone precio a cualquier línea.",
    "Across: the probability the model gave.": "Horizontal: la probabilidad que dio el modelo.",
    "Up: how often it happened.": "Vertical: cuántas veces pasó.",
    "Dots on the dashed line mean the stated probabilities are honest.": "Los puntos sobre la línea punteada significan que las probabilidades dadas son honestas.",
    "the projections beat a last five average in every market, and the probabilities are close to honest on games the model never saw.": "las proyecciones le ganan al promedio de los últimos cinco en todos los mercados, y las probabilidades son casi honestas en juegos que el modelo nunca vio.",
    "What this phone tells the page about its screen.": "Lo que este teléfono le dice a la página sobre su pantalla.",
    "Send a screenshot of this if the side rail is missing.": "Manda una captura de esto si falta el riel lateral.",
    "team pass attempts and carries from the spread and total, split by each player’s share, times his efficiency, adjusted for the defense.": "intentos de pase y acarreos del equipo según el spread y el total, repartidos por la parte de cada jugador, por su eficiencia, ajustado a la defensa.",
    "players the books quote have a bigger role than the model's recent-game average projects.": "los jugadores que las casas cotizan tienen un rol mayor que el que proyecta el promedio de juegos recientes del modelo.",
    "A quote is itself news: the book expects a full workload.": "Una cotización ya es noticia: la casa espera una carga completa.",
    "players the books quote have played about # percent more minutes than the model projects.": "los jugadores que las casas cotizan han jugado cerca de # por ciento más minutos que los que proyecta el modelo.",
    "A quote is itself news: the book expects a full night.": "Una cotización ya es noticia: la casa espera una noche completa.",
    "coaching changes, weather, snap share, anything after the daily pull.": "cambios de entrenador, clima, parte de snaps, cualquier cosa posterior a la consulta diaria.",
    "back to back rest and home or away.": "descanso en noches seguidas y local o visitante.",
    "Neither lowered the miss on games the model had not seen.": "Ninguno bajó el error en juegos que el modelo no había visto.",
    "# NFL player games tested. # players on this week's slate.": "# juegos de jugadores NFL probados. # jugadores en la cartelera de esta semana.",
    "# NBA player games tested. # players on tonight's slate.": "# juegos de jugadores NBA probados. # jugadores en la cartelera de esta noche.",
    "# NFL player games tested.": "# juegos de jugadores NFL probados.",
    "# players on this week's slate.": "# jugadores en la cartelera de esta semana.",
    "# NBA player games tested.": "# juegos de jugadores NBA probados.",
    "# players on tonight's slate.": "# jugadores en la cartelera de esta noche.",
    "Scored on probability.": "Evaluado por probabilidad.",
    "See the chart.": "Mira el gráfico.",
    "No book line yet.": "Todavía sin línea de casa.",
    "Fair line #.": "Línea justa #.",
    "Across # teammate pairs from real absences, the desk's minute shifts missed what happened by # a game, against # for assuming nothing changes, and pointed the right way # of the time on clear moves.": "En # pares de compañeros con ausencias reales, los cambios de minutos de la mesa fallaron lo que pasó por # por juego, frente a # de suponer que nada cambia, y apuntaron al lado correcto el # de las veces en movimientos claros.",
    "It gets the size of the shift right (average # against # actual).": "Acierta el tamaño del cambio (promedio # frente a # real).",
    "Its weak spot is picking which teammate takes the biggest share, so read the history table before leaning on one name.": "Su punto débil es elegir qué compañero se lleva la mayor parte, así que lee la tabla del historial antes de apoyarte en un nombre.",
    "Across # teammate pairs from real absences, the desk hands out carries the right way # of the time but only about half as many as backups actually got (# a game against #).": "En # pares de compañeros con ausencias reales, la mesa reparte los acarreos hacia el lado correcto el # de las veces, pero solo cerca de la mitad de los que de verdad recibieron los suplentes (# por juego frente a #).",
    "Its target shifts are no better than assuming nothing changes (off by # a game either way).": "Sus cambios de targets no son mejores que suponer que nada cambia (fallan por # por juego en ambos casos).",
    "When a lead back sits, trust the history column over the desk's number.": "Cuando un corredor principal se sienta, confía en la columna del historial antes que en el número de la mesa.",
    "Sit a player and the desk hands his targets and carries to the teammates most likely to absorb them, then reprices every prop.": "Sienta a un jugador y la mesa pasa sus targets y acarreos a los compañeros con más probabilidad de absorberlos, y luego vuelve a poner precio a cada prop.",
    "Sit a player and the desk hands his minutes to the teammates most likely to absorb them, then reprices every prop.": "Sienta a un jugador y la mesa pasa sus minutos a los compañeros con más probabilidad de absorberlos, y luego vuelve a poner precio a cada prop.",
    "Each card shows the change from the base case.": "Cada tarjeta muestra el cambio frente al caso base.",
    "Under the shift, what actually happened in the games he missed.": "Debajo del cambio, lo que de verdad pasó en los juegos que se perdió.",
    "No tickets yet.": "Todavía no hay boletos.",
    "Open a prop on the Board, enter the book line, and tap Log on its memo before the game starts.": "Abre un prop en el Tablero, escribe la línea de la casa y toca Registrar en su memo antes de que empiece el juego.",
    "Log paper trades too, so the record shows whether the model beats your book.": "Registra también las apuestas en papel, para que el récord muestre si el modelo le gana a tu casa.",
    "Each effect has its own switch.": "Cada efecto tiene su propio interruptor.",
    "They are display only: the model, the picks and the record are the same with every one of them off.": "Son solo visuales: el modelo, los picks y el récord son los mismos con todos apagados.",
    "Your phone's Reduce Motion setting turns them all off.": "El ajuste Reducir movimiento de tu teléfono los apaga todos.",
    "Your book is saved in this browser on this device.": "Tu libro se guarda en este navegador, en este dispositivo.",
    "It stays until you clear this site's data, and it does not follow you to another phone or browser.": "Se queda hasta que borres los datos de este sitio, y no te sigue a otro teléfono o navegador.",
    "Open tickets settle on their own when the next data refresh brings in the box score.": "Los boletos abiertos se resuelven solos cuando la próxima actualización de datos trae el box score.",
    "You can also settle one by hand with the buttons on its row.": "También puedes resolver uno a mano con los botones de su fila.",
    "Stakes are sized by fractional Kelly, cut by the confidence haircut, and capped at # of bankroll per prop.": "Los montos se calculan con Kelly fraccionado, se reducen con el recorte por confianza y tienen un tope de # de la banca por prop.",
    'Live record since ###': 'Récord en vivo desde ###',
    /* labels read by screen readers, and input hints */
    'Flip the card': 'Voltear la tarjeta', 'Add to your watch list': 'Agregar a tu lista de seguimiento', 'League': 'Liga', 'Section pages': 'Páginas de la sección',
    'Close the credit memo': 'Cerrar el memo', 'Credit memo': 'Memo', 'Open the credit memo': 'Abrir el memo', 'Sort': 'Ordenar', 'Pause': 'Pausa',
    'Replay the tape': 'Repetir la cinta', 'Scoreboard': 'Marcador', 'Game progress': 'Avance del juego', 'Desk record': 'Récord de la mesa', 'Board filters': 'Filtros del tablero',
    'Show prices at': 'Mostrar precios en', 'Search player or team': 'Buscar jugador o equipo', 'Game filters': 'Filtros de juegos', 'Prop filters': 'Filtros de props',
    'Track record': 'Historial', 'Desk chance #, break even #': 'Probabilidad de la mesa #, punto de equilibrio #', 'Line #': 'Línea #', 'Rank # of #': 'Puesto # de #',
    'Last # games against the line of #': 'Últimos # juegos contra la línea de #', 'Game: Every game': 'Juego: todos los juegos', 'Game picks record': 'Récord de picks de juegos',
    'Hard Rock price check': 'Revisión de precios de Hard Rock', 'Scenes': 'Escenas', 'Calibration chart': 'Gráfico de calibración', 'The parlay press': 'La prensa de parlays',
    'Projection implied by each book, the model and the desk, against the line of #': 'Proyección implícita de cada casa, el modelo y la mesa, contra la línea de #',
    'Chance of Over # by source, against the # the price needs': 'Probabilidad del Over # según la fuente, contra el # que necesita el precio',
    'Chance of Under # by source, against the # the price needs': 'Probabilidad del Under # según la fuente, contra el # que necesita el precio'
  };
  /* shorter words where the room is tight: the page switch under the header */
  const SUB = { 'Game record': 'Juegos', 'Stress test': 'Estrés' };
  /* sentences with inline pieces: {} marks each bold number or name, # each number in the plain text */
  const BL = {
/*__BL__*/
  };
  const STAT = { 'points': 'puntos', 'rebounds': 'rebotes', 'assists': 'asistencias', 'threes made': 'triples', 'receiving yards': 'yardas por recepción', 'rushing yards': 'yardas por tierra',
    'passing yards': 'yardas por pase', 'receptions': 'recepciones', 'anytime touchdown': 'touchdown en cualquier momento', 'passing tds': 'TD por pase', 'pass attempts': 'intentos de pase',
    'completions': 'pases completos', 'rush attempts': 'acarreos' };
  const stat = s => STAT[s.toLowerCase()], Stat = s => { const v = stat(s); return v && v.charAt(0).toUpperCase() + v.slice(1); };
  const SK = Object.keys(STAT).join('|');
  const DAY = { Sun: 'dom', Mon: 'lun', Tue: 'mar', Wed: 'mié', Thu: 'jue', Fri: 'vie', Sat: 'sáb' };
  const MON = { Jan: 'ene', Feb: 'feb', Mar: 'mar', Apr: 'abr', May: 'may', Jun: 'jun', Jul: 'jul', Aug: 'ago', Sep: 'sep', Oct: 'oct', Nov: 'nov', Dec: 'dic' };
  const DK = Object.keys(DAY).join('|'), MK = Object.keys(MON).join('|');
  const ROOF = { 'Outdoors': 'Al aire libre', 'Dome': 'Domo', 'Retractable roof': 'Techo retráctil' };
  const POS = { guards: 'guardias', forwards: 'aleros', centers: 'centros' };
  const RX = [
    [/^The card from (.+)$/, m => `La cartelera del ${m[1]}`],
    [/^(\d{4}-\d\d-\d\d) · finished$/, m => `${m[1]} · terminado`],
    [new RegExp('^(.+) (Over|Under) ([\\d.]+) (' + SK + ')$', 'i'), m => `${m[1]} ${m[2]} ${m[3]} ${stat(m[4])}`],
    [new RegExp('^(Over|Under) ([\\d.]+) (' + SK + ')$', 'i'), m => `${m[1]} ${m[2]} ${stat(m[3])}`],
    [new RegExp('^(.+) · (' + SK + ')$', 'i'), m => `${m[1]} · ${m[2].charAt(0) === m[2].charAt(0).toLowerCase() ? stat(m[2]) : Stat(m[2])}`],
    [new RegExp('^(NBA|NFL) (' + SK + ')$', 'i'), m => `${Stat(m[2])} ${m[1]}`],
    [new RegExp('^As a projection · (' + SK + ')$', 'i'), m => `Como proyección · ${stat(m[1])}`],
    [/^(.+), no cut$/, m => `${m[1]}, sin comisión`],      // v4.17.0: the ruler names the bet's own book
    [/^desk's chance it goes (over|under)$/, m => `prob. de la mesa de que sea ${m[1]}`],
    [/^(guards|forwards|centers) · (.+)$/, m => `${POS[m[1]]} · ${m[2]}`],
    [/^Our ratings (\w+) ([+\-−]?[\d.]+) · ratings covered ([\d.]+%) in testing \((\d+) games\)$/, m => `Nuestros ratings ${m[1]} ${m[2]} · los ratings cubrieron ${m[3]} en pruebas (${m[4]} juegos)`],
    [/^Our ratings (\w+) ([+\-−]?[\d.]+) · covered ([\d.]+%) at this gap \((\d+) games\)$/, m => `Nuestros ratings ${m[1]} ${m[2]} · cubrió ${m[3]} con esta diferencia (${m[4]} juegos)`],
    [/^Open-source model · its line (\w+) ([+\-−]?[\d.]+) · plays went ([\d-]+) at the close since (\d+)$/, m => `Modelo de código abierto · su línea ${m[1]} ${m[2]} · sus jugadas van ${m[3]} al cierre desde ${m[4]}`],
    [/^Total ([\d.]+)(?: → ([\d.]+) \((up|down) ([\d.]+)\)|, no move)( · favourite pulled back to ([+\-−]?[\d.]+))? · opener: (nfelo|first pull (\S+))$/, m =>
      `Total ${m[1]}${m[2] ? ` → ${m[2]} (${m[3] === 'up' ? 'subió' : 'bajó'} ${m[4]})` : ', sin movimiento'}${m[5] ? ` · el favorito regresó a ${m[6]}` : ''} · apertura: ${m[8] ? 'primera consulta ' + m[8] : 'nfelo'}`],
    [/^(\w+) at (\w+) · inputs from the books' spread and total$/, m => `${m[1]} en ${m[2]} · datos del spread y el total de las casas`],
    [/^(.+) ([\d.]+) (pts|yds) or less$/, m => `${m[1]} ${m[2]} ${m[3]} o menos`],
    [/^lines moved toward the healthier side ([\d-]+) in tests; against the closing line ([\d-]+), no edge · ESPN (\w+) ([\d:]+ [AP]M)$/, m => `las líneas se movieron hacia el lado más sano ${m[1]} en pruebas; contra la línea de cierre ${m[2]}, sin ventaja · ESPN ${DAY[m[3]] || m[3]} ${m[4]}`],
    [/^starters: (\d+%)\+ of snaps over the last three games · ESPN (\w+) ([\d:]+ [AP]M)$/, m => `titulares: ${m[1]}+ de los snaps en los últimos tres juegos · ESPN ${DAY[m[2]] || m[2]} ${m[3]}`],
    [/^His last (\d+) in (.+), against (this week's|tonight's) line of ([\d.]+)\.$/, m => `Sus últimos ${m[1]} en ${un(m[2])}, contra la línea de ${m[3] === "tonight's" ? 'esta noche' : 'esta semana'} de ${m[4]}.`],
    [/^\{\}, (\w+) ([\d.]+), (\w+) ([\d.]+)\.$/, m => m[0]],
    [/^best · (\w+)$/, m => `mejor · ${m[1]}`], [/^(.+) · best bet$/, m => `${m[1]} · mejor apuesta`],
    [/^Later line check · ([\d:]+ [AP]M ET), (late|evening|relay)$/, m => `Revisión posterior de línea · ${m[1]}, ${{ late: 'tardía', evening: 'tarde', relay: 'relevo' }[m[2]]}`],
    [/^Desk projection ([\d.]+) (.+?) \(model ([\d.]+)\) · (Over|Under) ([\d.]+) (.+?) at ([+\-−]?\d+) · rated (\w+)$/, m => `Proyección de la mesa ${m[1]} ${m[2]} (modelo ${m[3]}) · ${m[4]} ${m[5]} ${m[6]} a ${m[7]} · nota ${m[8]}`],
    [/^(.+) to win$/, m => `${m[1]} a ganar`], [/^(.+) allows$/, m => `${m[1]} permite`], [/^(\S+) wins$/, m => `Gana ${m[1]}`], [/^(\S+) scores$/, m => `${m[1]} anota`],
    [/^(\S+) healthier$/, m => `${m[1]} más sano`], [/^(.+) playing$/, m => `${m[1]} juega`], [/^rated (AAA|AA|A|BBB|BB|B|C)$/, m => `nota ${m[1]}`], [/^rated HOLD$/, () => 'en espera'],
    [new RegExp('^(@|vs) (\\S+) · (' + DK + ') ([\\d:]+ [AP]M)$'), m => `${m[1]} ${m[2]} · ${DAY[m[3]]} ${m[4]}`],
    [new RegExp('^(?:(' + DK + '), )?(' + MK + ') (\\d+)(?: to (\\d+))?(?: · ([\\d:]+ [AP]M))?(?: · (Outdoors|Dome|Retractable roof))?( finals)?$'), m =>
      (m[7] ? 'Finales del ' : '') + (m[1] ? DAY[m[1]] + ', ' : '') + MON[m[2]] + ' ' + m[3] + (m[4] ? ' a ' + m[4] : '') + (m[5] ? ' · ' + m[5] : '') + (m[6] ? ' · ' + ROOF[m[6]] : '')],
    [new RegExp('^(' + MK + ') (\\d+), ([\\d:]+ [AP]M)$'), m => `${MON[m[1]]} ${m[2]}, ${m[3]}`], [/^Today ([\d:]+\s?[AaPp]\.?\s?[Mm]\.?)$/, m => `Hoy ${m[1]}`],
    [/^(\d{1,2} [a-zñ.]+) to (\d{1,2})$/i, m => `${m[1]} a ${m[2]}`],
    [/^(\d{1,2} [a-zñ.]+) to (\d{1,2} [a-zñ.]+)$/i, m => `${m[1]} a ${m[2]}`],
    [new RegExp('^(' + MK + ') (\\d+) to (' + MK + ') (\\d+)$'), m => `${MON[m[1]]} ${m[2]} a ${MON[m[3]]} ${m[4]}`],
    [new RegExp('^Pick (\\d+): (.+), (\\w+), (' + SK + ')\\. (?:Rated (\\w+)|(On hold)): (Over|Under) ([\\d.]+) at ([+\\-−]?\\d+)\\. Desk projection ([\\d.]+)\\. Open the memo\\.$', 'i'), m =>
      `Pick ${m[1]}: ${m[2]}, ${m[3]}, ${Stat(m[4])}. ${m[6] ? 'En espera' : 'Nota ' + m[5]}: ${m[7]} ${m[8]} a ${m[9]}. Proyección de la mesa ${m[10]}. Abrir el memo.`]
  ];
  /* units as the case files name them */
  const UNIT = { 'points': 'puntos', 'rebounds': 'rebotes', 'assists': 'asistencias', 'threes': 'triples', 'points, rebounds and assists': 'puntos, rebotes y asistencias',
    'points and rebounds': 'puntos y rebotes', 'points and assists': 'puntos y asistencias', 'rebounds and assists': 'rebotes y asistencias', 'passing yards': 'yardas por pase',
    'pass attempts': 'intentos de pase', 'completions': 'pases completos', 'passing touchdowns': 'touchdowns por pase', 'rushing yards': 'yardas por tierra', 'carries': 'acarreos',
    'catches': 'recepciones', 'receiving yards': 'yardas por recepción', 'touchdowns': 'touchdowns' };
  const un = u => UNIT[u] || u, O = '[+\\-−]?\\d+';
  /* one sentence at a time, for text built from several of them */
  const SX = [
    [new RegExp('^(.+?) has the (Over|Under|Yes|No) ([\\d.]+)( \\(alternate line\\))? at (' + O + '), which needs ([\\d.]+%) to break even\\.$'), m => `${m[1]} tiene el ${m[2]} ${m[3]}${m[4] ? ' (línea alterna)' : ''} a ${m[5]}, que necesita ${m[6]} para salir a mano.`],
    [new RegExp('^(.+?) has the (Over|Under|Yes|No) ([\\d.]+)( \\(alternate line\\))? at (' + O + '), which needs ([\\d.]+%) to break even: you risk ([\\d.]+) to win ([\\d.]+)\\.$'), m => `${m[1]} tiene el ${m[2]} ${m[3]}${m[4] ? ' (línea alterna)' : ''} a ${m[5]}, que necesita ${m[6]} para salir a mano: arriesgas ${m[7]} para ganar ${m[8]}.`],
    [/^(\d+) other books on the main line imply ([\d.]+) (.+)\.$/, m => `${m[1]} casas más en la línea principal implican ${m[2]} ${un(m[3])}.`],
    [/^(?:NBA|NFL): \d+ sides priced.*$/, m => { const o = []; for (const x of m[0].split(' · ')) { const q = /^(NBA|NFL): (\d+) sides priced, (\d+) cleared every test, (\d+) bet(?:, (\d+) confident of (\d+) likely quotes)?$/.exec(x); if (!q) return null;
      o.push(`${q[1]}: ${q[2]} lados con precio, ${q[3]} pasaron todas las pruebas, ${q[4]} apostados${q[5] ? `, ${q[5]} de confianza entre ${q[6]} cotizaciones probables` : ''}`); } return o.join(' · '); }],
    [/^(\d+) settled: (\d+) graded(?:, (\d+) push or void)?(?:, (\d+) replaced by a later ticket)?$/, m => `${m[1]} resueltos: ${m[2]} calificados${m[3] ? `, ${m[3]} empate o anulado` : ''}${m[4] ? `, ${m[4]} reemplazados por un boleto posterior` : ''}`],
    [/^The others: (.+)\.$/, m => `Las demás: ${m[1]}.`], [/^(.+?)'s own prices say ([\d.]+%)\.$/, m => `Los precios de ${m[1]} dicen ${m[2]}.`],
    [/^(.+?) is the worst of the prices on this side, so the model has to carry the bet\.$/, m => `${m[1]} tiene el peor precio de este lado, así que el modelo tiene que sostener la apuesta.`],
    [/^No real gap: (.+?) is in line with the market\.$/, m => `Sin diferencia real: ${m[1]} está en línea con el mercado.`],
    [/^The model projects ([\d.]+) (.+?)(?: on (\d+) minutes)?\.$/, m => `El modelo proyecta ${m[1]} ${un(m[2])}${m[3] ? ' en ' + m[3] + ' minutos' : ''}.`],
    [/^Last (\d+): ([\d., -]+)\.$/, m => `Últimos ${m[1]}: ${m[2]}.`],
    [/^(Cleared|Stayed under) ([\d.]+) in (\d+) of (\d+)(?: with (\d+) landing on the number)?\.$/, m => `${m[1] === 'Cleared' ? 'Superó' : 'Se quedó por debajo de'} ${m[2]} en ${m[3]} de ${m[4]}${m[5] ? ' con ' + m[5] + ' justo en el número' : ''}.`],
    [/^Out for (\w+): (.+)\.$/, m => `Fuera en ${m[1]}: ${m[2]}.`], [/^Nobody is listed out for (\w+)\.$/, m => `Nadie aparece fuera en ${m[1]}.`], [/^Questionable: (.+)\.$/, m => `Dudosos: ${m[1]}.`],
    [/^The model has (.+) at (\d+) minutes against a recent average of (\d+)\.$/, m => `El modelo le da a ${m[1]} ${m[2]} minutos frente a un promedio reciente de ${m[3]}.`],
    [/^(\w+) start a quarterback who did not play their last game\.$/, m => `${m[1]} abre con un quarterback que no jugó su último partido.`],
    [/^(\w+) allow (\d+%) (more|fewer) (.+) than the league average\.$/, m => `${m[1]} permite ${m[2]} ${m[3] === 'more' ? 'más' : 'menos'} ${un(m[4])} que el promedio de la liga.`],
    [/^(\w+) are a league average matchup for (.+)\.$/, m => `${m[1]} es un duelo promedio de la liga en ${un(m[2])}.`],
    [/^(\w+) are (at home|on the road)\.$/, m => `${m[1]} juega ${m[2] === 'at home' ? 'en casa' : 'de visitante'}.`],
    [/^(\w+) have allowed (\d+%) (more|less) (through the air|on the ground) than an average defense\.$/, m => `${m[1]} ha permitido ${m[2]} ${m[3] === 'more' ? 'más' : 'menos'} ${m[4] === 'on the ground' ? 'por tierra' : 'por aire'} que una defensa promedio.`],
    [/^The (home|road) side is favored by ([\d.]+) with a total of ([\d.]+)\.$/, m => `El equipo ${m[1] === 'home' ? 'local' : 'visitante'} es favorito por ${m[2]} con un total de ${m[3]}.`],
    [/^Rated (AAA|AA|A|BBB|BB|B|C)\.$/, m => `Nota ${m[1]}.`],
    [/^(.+?)'s number on (.+) is out of line with the other (\d+) books, and the (Over|Under) is the side they lean to\.$/, m => `El número de ${m[1]} para ${m[2]} está fuera de línea con las otras ${m[3]} casas, y el ${m[4]} es el lado al que se inclinan.`],
    [/^(.+?) is priced like the other books\.$/, m => `${m[1]} tiene un precio como el de las otras casas.`],
    [/^The edge is the model seeing (more|fewer) (.+) for (.+) than any of them\.$/, m => `La ventaja es que el modelo ve ${m[1] === 'more' ? 'más' : 'menos'} ${un(m[2])} para ${m[3]} que cualquiera de ellas.`],
    [/^(.+?) is softer than the other books on the (Over|Under), and the model leans the same way\.$/, m => `${m[1]} está más blando que las otras casas en el ${m[2]}, y el modelo se inclina hacia el mismo lado.`],
    [/^Only (\d+) other books? quoting it\.$/, m => m[1] === '1' ? 'Solo 1 casa más lo cotiza.' : `Solo ${m[1]} casas más lo cotizan.`],
    [/^At that pull (.+?) had the (Over|Under|Yes|No) ([\d.]+) at \{\}\.$/, m => `En esa consulta ${m[1]} tenía el ${m[2]} ${m[3]} a {}.`],
    [/^Then (\d+) books made this a \{\} shot, (up|down) ([\d.]+) points since the bet\.$/, m => `Luego ${m[1]} casas le dieron una probabilidad de {}, ${m[2] === 'up' ? 'subió' : 'bajó'} ${m[3]} puntos desde la apuesta.`],
    [/^(.+?) has the (Over|Under|Yes|No) ([\d.]+) at \{\} now\.$/, m => `${m[1]} tiene el ${m[2]} ${m[3]} a {} ahora.`],
    [new RegExp('^The ticket as held \\((Over|Under|Yes|No) ([\\d.]+) at (' + O + ')\\) is a \\{\\} shot by the desk\'s latest number, edge \\{\\}\\.$'), m => `El boleto como está (${m[1]} ${m[2]} a ${m[3]}) tiene una probabilidad de {} según el número más reciente de la mesa, ventaja {}.`]
  ];
  function one(x) { let v = core(x); if (v != null) return v; for (const [re, fn] of SX) { const m = re.exec(x); if (m) { v = fn(m); if (v != null) return v; } } return null; }
  function cut(s) { const out = []; let st = 0;
    for (let i = 0; i < s.length - 2; i++) if ((s[i] === '.' || s[i] === '?' || s[i] === '!') && s[i + 1] === ' ' && /[A-Z{\d]/.test(s[i + 2])) { const left = s.slice(st, i + 1); if (/(?:^|[\s(.])[A-Z]\.$/.test(left)) continue; out.push(left); st = i + 2; }
    out.push(s.slice(st)); return out; }
  /* every sentence has to have its Spanish, or the whole piece stays in English */
  function para(s) { const lead = /^(?:\{\} )*/.exec(s)[0], parts = cut(s.slice(lead.length)), out = [];
    for (const x of parts) { const v = one(x); if (v == null) return null; out.push(v); } return lead + out.join(' '); }
  const NUM = /[+\-−]?\$?\d+(?:[.,:]\d+)*%?/g, cache = new Map();
  function core(s) {
    let v = ES[s]; if (v != null) return v;
    const caps = [], k = s.replace(NUM, m => (caps.push(m), '#'));
    if (caps.length && (v = ES[k]) != null) { let i = 0; return v.replace(/#(\d)?/g, (_, d) => caps[d ? d - 1 : i++]); }
    for (const [re, fn] of RX) { const m = re.exec(s); if (m) { const r = fn(m); if (r != null && !/undefined/.test(r)) return r; } }
    return null;
  }
  /* the Spanish for a piece of text, or null if there is none (it then stays as written) */
  function tr(raw) {
    if (!raw || raw.length > 1500 || !/[A-Za-z]{2}/.test(raw)) return null;
    let hit = cache.get(raw); if (hit !== undefined) return hit || null;
    const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(raw), flat = m[2].replace(/\s+/g, ' '); let v = core(flat); if (v == null && flat.length > 20) v = para(flat);
    hit = v == null ? null : m[1] + v + m[3];
    if (cache.size > 8000) cache.clear(); cache.set(raw, hit || false); return hit;
  }

  let lang = 'en'; try { if (localStorage.getItem(KEY) === 'es') lang = 'es'; } catch (e) {}
  const T = new WeakMap(), A = new WeakMap(), ATTRS = ['aria-label', 'title', 'placeholder'];
  const SKIP = 'script,style,textarea,[data-noi18n],.seal,[contenteditable]';
  const skipped = n => { const e = n.nodeType === 1 ? n : n.parentElement; return !e || !!e.closest(SKIP); };
  /* a word inside an English sentence is left alone, so a line never comes out half and half */
  function inProse(n) {
    for (let p = n.parentNode, d = 0; p && d < 2; p = p.parentNode, d++) {
      if (p.nodeType !== 1 || p === document.body) break;
      for (let c = p.firstChild; c; c = c.nextSibling) if (c !== n && c.nodeType === 3) { if (T.has(c)) continue; const en = c.nodeValue; if ((en.match(/\b[a-z]{2,}\b/g) || []).length >= 3 && tr(en) == null) return true; }
    }
    return false;
  }
  let dirty = false;
  /* v4.5.1 a sentence with numbers or names set in bold inside it. The key is the sentence with {} where each inline piece sits;
     the Spanish keeps the same pieces in the same order. BL holds these (see below ES). */
  const INL = /^(B|I|EM|STRONG|SPAN|SMALL|A|U|ABBR|MARK)$/, bcache = new Map();
  function block(p) {
    if (!p || p.nodeType !== 1 || skipped(p)) return false;
    const kids = [...p.childNodes]; let els = 0, key = '';
    for (const c of kids) {
      if (c.nodeType === 3) { const r = T.get(c); key += r ? r.en : c.nodeValue; }
      else if (c.nodeType === 1 && INL.test(c.tagName) && !c.firstElementChild) { els++; key += '{}'; }
      else if (c.nodeType === 8) continue; else return false;
    }
    if (!els) return false;
    const lead = /^\s*/.exec(key)[0], tail = /\s*$/.exec(key)[0]; key = key.replace(/\s+/g, ' ').trim();
    let out = bcache.get(key);
    if (out === undefined) { const caps = [], k = key.replace(NUM, m => (caps.push(m), '#')), v = BL[k]; let i = 0;
      out = v != null ? v.replace(/#(\d)?/g, (_, d) => caps[d ? d - 1 : i++]) : para(key);
      if (out == null || out.split('{}').length !== els + 1) out = false;
      if (bcache.size > 4000) bcache.clear(); bcache.set(key, out); }
    if (!out) return false;
    const parts = out.split('{}'); parts[0] = lead + parts[0]; parts[els] += tail;
    let slot = 0, cur = null;                       // one text node per slot; made where the page has none
    const put = () => { if (!cur) return; const en = T.get(cur) ? T.get(cur).en : cur.nodeValue; T.set(cur, { en, es: parts[slot] }); if (cur.nodeValue !== parts[slot]) cur.nodeValue = parts[slot]; };
    for (const c of kids) {
      if (c.nodeType === 3) { if (cur) { const r = T.get(c); T.set(c, { en: r ? r.en : c.nodeValue, es: '' }); if (c.nodeValue) c.nodeValue = ''; } else cur = c; }
      else if (c.nodeType === 1) { if (!cur) { cur = document.createTextNode(''); p.insertBefore(cur, c); } put(); slot++; cur = null; }
    }
    if (!cur) { cur = document.createTextNode(''); p.appendChild(cur); } put();
    for (const c of kids) if (c.nodeType === 1 && c.firstChild && c.firstChild.nodeType === 3) text(c.firstChild);
    dirty = true; return true;
  }
  function text(n) {
    const cur = n.nodeValue, r = T.get(n);
    if (r && cur === r.es) { if (lang === 'en') { n.nodeValue = r.en; T.delete(n); dirty = true; } return; }
    if (lang !== 'es') return;
    const sub = SUB[cur.trim()] && n.parentElement && n.parentElement.closest('#subnav'), es = sub ? SUB[cur.trim()] : tr(cur);
    if (es == null || es === cur || skipped(n) || inProse(n)) { if (r) T.delete(n); if (es == null && cur.trim().length > 1) block(n.parentNode); return; }
    T.set(n, { en: cur, es }); n.nodeValue = es; dirty = true;
  }
  function attrs(el) {
    let st = A.get(el);
    for (const a of ATTRS) { const cur = el.getAttribute(a); if (cur == null) continue; const r = st && st[a];
      if (r && cur === r.es) { if (lang === 'en') { el.setAttribute(a, r.en); delete st[a]; } continue; }
      if (lang !== 'es') continue;
      const es = tr(cur); if (es == null || es === cur || skipped(el)) continue;
      if (!st) A.set(el, st = {}); st[a] = { en: cur, es }; el.setAttribute(a, es); }
  }
  function sweep(root) {
    if (root.nodeType === 3) return text(root); if (root.nodeType !== 1) return;
    attrs(root); root.querySelectorAll('[aria-label],[title],[placeholder]').forEach(attrs);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), list = []; let n; while ((n = w.nextNode())) list.push(n);
    list.forEach(text);
  }
  /* toggles and the tab marker measure their labels, so they are placed again once the words have changed */
  let tm = 0;
  function relay() { if (!dirty || tm) return; tm = requestAnimationFrame(() => { tm = 0; dirty = false;
    try { placeInk(); edgeFade(); document.querySelectorAll('.seg').forEach(sg => placeSeg(sg, false)); } catch (e) {} }); }
  const mo = new MutationObserver(recs => {
    if (lang !== 'es') return;
    for (const r of recs) {
      if (r.type === 'characterData') text(r.target);
      else if (r.type === 'attributes') attrs(r.target);
      else r.addedNodes.forEach(sweep);
    }
    relay();
  });
  const watch = () => mo.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });

  function mark() { const R = document.documentElement; R.lang = lang; R.dataset.flLang = lang;
    const k = document.getElementById('flLang'); if (k) k.setAttribute('aria-label', lang === 'es' ? 'EN ES. Idioma: español. Cambiar a inglés' : 'EN ES. Language: English. Switch to Spanish'); }      // v4.21.0: the name a screen reader hears starts with the letters on the key
  function set(l, save) {
    lang = l === 'es' ? 'es' : 'en';
    if (save !== false) try { localStorage.setItem(KEY, lang); } catch (e) {}
    mo.disconnect(); mark(); sweep(document.body); watch(); dirty = true; relay();
    const b = document.getElementById('flLangBar'); if (b) { b.classList.add('off'); setTimeout(() => b.remove(), 400); }
  }

  /* the EN / ES key beside the name, and the one-time offer for a phone set to Spanish */
  const css = document.createElement('style');
  css.textContent = `.fl-lang{position:relative;flex:0 0 auto;display:inline-grid;grid-template-columns:1fr 1fr;gap:2px;width:max-content;height:30px;padding:3px;border:2px solid var(--ink);border-radius:9px;background:var(--tote);box-shadow:inset 0 2px 5px rgba(0,0,0,.55);font:700 12px/1 var(--fx-ui);letter-spacing:.1em;color:var(--led-mute);cursor:pointer;-webkit-tap-highlight-color:transparent}
.fl-lang::before{content:"";position:absolute;inset:-8px -4px}
.fl-lang span{display:grid;place-items:center;min-width:21px;padding:0 1px;border-radius:5px;transition:background .18s,color .18s,box-shadow .18s}
html[data-fl-lang="es"] .fl-lang [data-l="es"],html:not([data-fl-lang="es"]) .fl-lang [data-l="en"]{background:linear-gradient(#ffdc8f,#ffb833);color:#1d1404;box-shadow:0 0 8px rgba(255,184,51,.5)}
.fl-lang:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.fl-langbar{position:fixed;z-index:28;left:max(12px,env(safe-area-inset-left,0px));right:calc(var(--sar,0px) + 12px);bottom:calc(env(safe-area-inset-bottom,0px) + 12px);max-width:460px;margin-inline:auto;display:flex;flex-wrap:wrap;align-items:center;gap:10px 12px;padding:12px 14px;border:2px solid var(--ink);border-radius:14px;background:var(--tote);color:var(--chalk);box-shadow:0 10px 28px rgba(0,0,0,.35);transition:transform .32s cubic-bezier(.2,.8,.2,1),opacity .2s}
.fl-langbar.off{transform:translateY(16px);opacity:0;pointer-events:none}
.fl-langbar p{margin:0;flex:1 1 170px;min-width:0;font:500 12.5px/1.3 var(--fx-ui);color:var(--led-mute)}
.fl-langbar p b{display:block;margin-bottom:3px;font:700 17px/1.15 var(--fx-ui);letter-spacing:.02em;color:var(--led)}
.fl-langbar div{display:flex;gap:8px;flex:0 0 auto}
.fl-langbar button{min-height:40px;padding:0 14px;border:1px solid var(--tote-rule);border-radius:8px;background:none;color:var(--chalk);font:700 13px/1 var(--fx-ui);letter-spacing:.08em;text-transform:uppercase;cursor:pointer}
.fl-langbar button[data-l="es"]{border-color:#5a3d06;background:linear-gradient(#ffdc8f,#ffb833);color:#1d1404}
.fl-langbar button:focus-visible{outline:2px solid var(--led);outline-offset:2px}
@media (prefers-reduced-motion:reduce){.fl-lang span,.fl-langbar{transition:none}}`;
  document.head.appendChild(css);
  const brand = document.querySelector('.top-in .brand');
  if (brand) { const k = document.createElement('button'); k.id = 'flLang'; k.className = 'fl-lang'; k.type = 'button'; k.setAttribute('data-noi18n', '');
    k.innerHTML = '<span data-l="en" aria-hidden="true">EN</span> <span data-l="es" aria-hidden="true">ES</span>';
    k.addEventListener('click', () => set(lang === 'es' ? 'en' : 'es')); brand.insertAdjacentElement('afterend', k); }
  let chosen = null; try { chosen = localStorage.getItem(KEY); } catch (e) {}
  const wants = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || '']).some(l => /^es\b/i.test(l));
  if (!chosen && wants) {
    const b = document.createElement('div'); b.id = 'flLangBar'; b.className = 'fl-langbar off'; b.setAttribute('role', 'region'); b.setAttribute('aria-label', 'Idioma'); b.setAttribute('data-noi18n', '');
    b.innerHTML = '<p lang="es"><b>¿Ver Fair Line en español?</b>Menús, tarjetas y etiquetas ya están traducidos. Algunas explicaciones siguen en inglés por ahora.</p><div><button type="button" data-l="es" lang="es">Español</button><button type="button" data-l="en" lang="en">English</button></div>';
    b.addEventListener('click', e => { const t = e.target.closest('button[data-l]'); if (t) set(t.dataset.l); });
    document.body.appendChild(b); requestAnimationFrame(() => requestAnimationFrame(() => b.classList.remove('off')));
  }
  mark(); if (lang === 'es') { sweep(document.body); dirty = true; relay(); } watch();
  return { get lang() { return lang; }, set, tr, has: n => T.has(n),
    keys(root) { const out = new Map(), seen = new Set(), w = document.createTreeWalker(root || document.body, NodeFilter.SHOW_TEXT); let n;
      while ((n = w.nextNode())) { if (T.has(n) || !/[A-Za-z]{3}/.test(n.nodeValue) || skipped(n)) continue; const p = n.parentNode; if (!p.getClientRects || !p.getClientRects().length) continue;
        let k = null, t = p; for (let d = 0; d < 2 && t && !k; d++, t = t.parentNode) { if (t.nodeType !== 1 || seen.has(t)) { if (seen.has(t)) k = ''; continue; } let key = '', els = 0, ok = true;
          for (const c of t.childNodes) { if (c.nodeType === 3) key += c.nodeValue; else if (c.nodeType === 1 && INL.test(c.tagName) && !c.firstElementChild) { els++; key += '{}'; } else if (c.nodeType !== 8) { ok = false; break; } }
          if (ok && els && (d === 0 || t.contains(p))) { seen.add(t); k = 'B\t' + key.replace(/\s+/g, ' ').trim().replace(NUM, '#'); } }
        if (k === '') continue; if (!k) k = 'T\t' + n.nodeValue.replace(/\s+/g, ' ').trim().replace(NUM, '#');
        out.set(k, (out.get(k) || 0) + 1); } return [...out.entries()]; } };
})();
try { window.FL_LANG = I18N; } catch (e) {}
