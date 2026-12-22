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
    'Biggest gap': 'Mayor diferencia', 'Best teams': 'Mejores equipos', 'Game of the day': 'Juego del día', 'Winner': 'Ganador', 'To win': 'Para ganar',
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
    'Stats through': 'Datos hasta', 'Updated': 'Actualizado', 'Stale': 'Atrasado',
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
    'Edge plays': 'Jugadas con ventaja', 'Confident plays': 'Jugadas de confianza', 'Stakes': 'Montos', 'leans': 'leans', 'evening pass': 'corrida de la tarde',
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
    'Hard Rock, no cut': 'Hard Rock, sin comisión', 'Gambling problem? Call': '¿Problemas con el juego? Llama al', 'Model alone': 'Solo el modelo', 'Model, centred': 'Modelo, centrado', 'Lineup': 'Alineación', 
    'Case file': 'Expediente', 'Lean over': 'Tiende al Over', 'Lean under': 'Tiende al Under', 'Lean yes': 'Tiende al sí', 'Lean no': 'Tiende al no', 'Lean': 'Lean',
    'Line move': 'Movimiento de línea', 'Consensus': 'Consenso', 'Watch list': 'Lista de seguimiento', 'Injuries': 'Lesiones', 'Catches': 'Recepciones',
    'Yards': 'Yardas', 'Market': 'Mercado', 'Player': 'Jugador', 'Team': 'Equipo', 'no play': 'sin jugada', 'Open': 'Abrir', 'Out': 'Fuera',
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
    'Clear': 'Borrar', 'Edges': 'Ventajas', 'Leans': 'Tendencias', 'Show # more of #': 'Mostrar # más de #', 'No edge': 'Sin ventaja',
    /* stats */
    'Points': 'Puntos', 'Rebounds': 'Rebotes', 'Assists': 'Asistencias', 'Threes made': 'Triples', 'Passing yards': 'Yardas por pase', 'Receiving yards': 'Yardas por recepción',
    'Rushing yards': 'Yardas por tierra', 'Receptions': 'Recepciones', 'Pass attempts': 'Intentos de pase', 'Completions': 'Pases completos', 'Rush attempts': 'Acarreos',
    'Passing TDs': 'TD por pase', 'Anytime touchdown': 'Touchdown en cualquier momento', 'Receiving': 'Recepción', 'Rushing': 'Por tierra', 'Passing': 'Pase',
    /* parlay */
    'legs': 'selecciones', 'Up to # legs': 'Hasta # selecciones', 'Pack it': 'Armarlo', 'The ticket prints here': 'El boleto se imprime aquí', 'On the belt': 'En la banda',
    'Your price': 'Tu precio', 'optional, to see the edge at it': 'opcional, para ver la ventaja a ese precio', 'Pick your legs': 'Elige tus selecciones',
    'Game lines': 'Líneas de juego', 'Find a player': 'Busca un jugador',
    /* games */
    'Spread, this season': 'Spread, esta temporada', 'Logged picks, to win': 'Picks registrados, a ganar',
    'Hard Rock price check.': 'Revisión de precios de Hard Rock.', '# units flat': '# unidades fijas', 'Closing line': 'Línea de cierre',
    'starts with the evening pull': 'empieza con la consulta de la tarde', 'The test': 'La prueba', 'Does the fair chance come true?': '¿Se cumple la probabilidad justa?',
    'Yesterday': 'Ayer', 'Today': 'Hoy', 'Tomorrow': 'Mañana', 'Tip-off': 'Salto inicial', 'Kickoff': 'Patada inicial', 'Weather': 'Clima', 'Wind # mph': 'Viento # mph',
    'Away': 'Visitante', 'Home': 'Local', 'Favourite': 'Favorito', 'Week': 'Semana', 'Week #': 'Semana #', 'week #': 'semana #', 'Round #': 'Ronda #', 'Round # ·': 'Ronda # ·',
    'Total # or less': 'Total # o menos', 'Totals': 'Totales', 'Spread, tested': 'Spread, probado', 'How it would have done': 'Cómo le habría ido',
    'What a move has meant': 'Qué ha significado un movimiento', 'How much to trust it.': 'Cuánto confiar en él.', 'Edge spots': 'Puntos con ventaja', 'Spread picks': 'Picks de spread', 'No pick': 'Sin pick', 'Pick': 'Pick',
    'Paper tracked, not staked': 'Seguimiento en papel, sin apuesta', 'Full season, closing lines': 'Temporada completa, líneas de cierre', 'Tested # to #': 'Probado de # a #', 'Break-even': 'Punto de equilibrio', 'at #': 'a #', 'Our number': 'Nuestro número', 'Gap': 'Diferencia', 'Best now': 'Mejor ahora',
    'Week # results': 'Resultados de la semana #', "No open spread picks. The next ones post with the late morning run once the week's lines are up.": 'No hay picks de spread abiertos. Los próximos se publican con la corrida de la mañana, cuando salgan las líneas de la semana.',
    'Our number is # or more points off the line. Each pick is kept at the line it was logged at. Break-even is #, and the long test sits right around it, so read these as opinions, not a proven edge.': 'Nuestro número está a # o más puntos de la línea. Cada pick se guarda con la línea a la que se registró. El punto de equilibrio es # y la prueba larga queda justo ahí, así que tómalos como opiniones, no como una ventaja probada.',
    '# off': '# de diferencia',
    'Yesterday, Today, Tomorrow · # games': 'Ayer, hoy, mañana · # juegos', 'Week # · # games': 'Semana # · # juegos', 'Week # finals': 'Finales de la semana #',
    /* research, sim, stress */
    'Film room': 'Sala de video', 'Alternate lines.': 'Líneas alternas.', 'Role matchups': 'Duelos por rol', 'Even': 'Parejo', 'Locked down': 'Cerrado',
    'Leans soft': 'Tiende a blando', 'Leans tough': 'Tiende a duro', 'Soft spot': 'Punto débil', 'Off bye': 'Tras descanso', 'Weight': 'Peso', 'Quarter': 'Cuarto',
    'Sheet # of #': 'Hoja # de #', 'Restart': 'Reiniciar', 'Margin, middle half': 'Margen, mitad central', 'Total, middle half': 'Total, mitad central', 'Wins': 'Gana',
    'Typical': 'Típico', 'Middle': 'Centro', 'Outliers': 'Atípicos', 'other ways it goes': 'otras formas en que sale', 'Box score of this run, live': 'Box score de esta corrida, en vivo',
    'How one run works': 'Cómo funciona una corrida', 'Where it starts': 'Dónde empieza', 'Ten thousand finishes': 'Diez mil finales', 'Wins it': 'Lo gana',
    'Projected score': 'Marcador proyectado', 'Total from the same inputs': 'Total con los mismos datos', 'Add the game to a parlay': 'Agregar el juego a un parlay',
    'Props, priced by the runs': 'Props, con precio según las corridas', 'Biggest lean': 'Mayor lean', 'Most likely over': 'Over más probable', 'Most likely under': 'Under más probable',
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
    'Price': 'Precio', 'All': 'Todos', 'All # sides': 'Los # lados', 'Lean #': 'Lean #', '#D+ rest': '#D+ descanso', 'PAUSED': 'EN PAUSA', 'REPLACED': 'REEMPLAZADO',
    'YES': 'SÍ', 'Yes #': 'Sí #', 'Retest · evening pull, # PM': 'Nueva prueba · consulta de la tarde, # PM', 'Retest · lineups pull, # PM': 'Nueva prueba · consulta de alineaciones, # PM',
    'Any game on the slate, its lines and its props': 'Cualquier juego de la cartelera, sus líneas y sus props',
    'Follow the move, bet at the close': 'Sigue el movimiento, apuesta al cierre', 'Same side, at the opening number': 'Mismo lado, al número de apertura',
    'only if you had it before the move': 'solo si lo tenías antes del movimiento', 'Totals: follow the move at the close': 'Totales: sigue el movimiento al cierre',
    'Track record · tested before each game': 'Historial · probado antes de cada juego', '# breaks even at #': '# sale a mano con #',
    'Price before prediction.': 'El precio antes que la predicción.', 'The model, the books, and how much weight each has earned.': 'El modelo, las casas y cuánto peso se ha ganado cada uno.',
    'The model\'s say against the market': 'El voto del modelo frente al mercado', 'When the model says #, does it happen #?': 'Cuando el modelo dice #, ¿pasa #?',
    'Market for calibration chart': 'Mercado para el gráfico de calibración', 'What this audit does and does not prove.': 'Lo que esta auditoría prueba y lo que no.',
    'Why centring is needed:': 'Por qué hace falta centrar:', '# band held': 'Banda de # cumplida',
    'Screen check': 'Revisión de pantalla', 'Screen': 'Pantalla', 'Layout width': 'Ancho del diseño', 'Visible area': 'Área visible',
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
    'A lean needs #.': 'Un lean necesita #.', 'The edge clears, but after the confidence haircut the expected value falls short.': 'La ventaja alcanza, pero tras el recorte por confianza el valor esperado se queda corto.',
    'It cleared every test.': 'Pasó todas las pruebas.', 'The desk already had this player, two bets in this game, or three for the day.': 'La mesa ya tenía a este jugador, dos apuestas en este juego o tres en el día.',
    'ON TRIAL': 'A PRUEBA', 'NO SECOND BOOK': 'SIN SEGUNDA CASA', 'QUESTIONABLE': 'DUDOSO', 'ROLE UNKNOWN': 'ROL INCIERTO', 'HOLD: NEWS?': 'ESPERA: ¿NOTICIA?', 'PRICE': 'PRECIO',
    'THIN FILE': 'POCO HISTORIAL', 'MINUTES': 'MINUTOS', 'THIN EDGE': 'VENTAJA CORTA', 'HAIRCUT': 'RECORTE', 'CAP': 'TOPE',
    'The desk holds {}.': 'La mesa tiene {}.', 'Then # books made this a {} shot.': 'Luego # casas le dieron una probabilidad de {}.', 'Line value {}.': 'Valor de línea {}.',
    'The later line beat the desk.': 'La línea posterior le ganó a la mesa.', 'One bet proves nothing; the average over many does.': 'Una apuesta no prueba nada; el promedio de muchas sí.',
    'The desk beat the later line.': 'La mesa le ganó a la línea posterior.',
    'This is the last pull before tip (the # PM evening pass), not the final closing number.': 'Esta es la última consulta antes del salto inicial (la corrida de la tarde de las # PM), no el número final de cierre.',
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
    'the closest calls from ### and the test each one failed': 'los casos más reñidos del ### y la prueba que falló cada uno',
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
    "Spread picks (#+ points off the line): ## (#), above # in # of # seasons.": "Picks de spread (a #+ puntos de la línea): ## (#), por encima de # en # de # temporadas.",
    "The spread picks, #+ points off the line, went ## (#), about break-even.": "Los picks de spread, a #+ puntos de la línea, van ## (#), cerca del punto de equilibrio.",
    "A bigger gap has not meant a better pick: ## from # to # points, ## from # to #, ## past that.": "Una diferencia mayor no ha significado un mejor pick: ## de # a # puntos, ## de # a #, ## por encima de eso.",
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
    "Defense by position is what each defense gives up a game to guards, forwards and centers this season against the league average, and its rank (## gives up the most; green is a top# soft spot, red a bottom# tough one).": "Defensa por posición es lo que cada defensa permite por juego a guardias, aleros y centros esta temporada frente al promedio de la liga, y su puesto (el n.º # permite más; verde es un punto débil del top#, rojo uno duro de los últimos#).",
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
    "Legs from one game are priced together from the # runs kept from that game; legs from different games are multiplied": "A las selecciones de un mismo juego se les pone precio juntas con las # corridas guardadas de ese juego; las de juegos distintos se multiplican",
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
  const SUB = { 'Game record': 'Juegos', 'Stress test': 'Estrés', 'Desk record': 'Mesa' };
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
    [/^lines moved toward the healthier side ([\d-]+) in tests; against the closing line ([\d-]+), no edge · ESPN (\S+) (.+)$/, m => `las líneas se movieron hacia el lado más sano ${m[1]} en pruebas; contra la línea de cierre ${m[2]}, sin ventaja · ESPN ${DAY[m[3]] || m[3]} ${m[4]}`],
    [/^starters: (\d+%)\+ of snaps over the last three games · ESPN (\S+) (.+)$/, m => `titulares: ${m[1]}+ de los snaps en los últimos tres juegos · ESPN ${DAY[m[2]] || m[2]} ${m[3]}`],
    [/^His last (\d+) in (.+), against (this week's|tonight's) line of ([\d.]+)\.$/, m => `Sus últimos ${m[1]} en ${un(m[2])}, contra la línea de ${m[3] === "tonight's" ? 'esta noche' : 'esta semana'} de ${m[4]}.`],
    [/^\{\}, (\w+) ([\d.]+), (\w+) ([\d.]+)\.$/, m => m[0]],
    [/^best · (\w+)$/, m => `mejor · ${m[1]}`], [/^(.+) · best bet$/, m => `${m[1]} · mejor apuesta`],
    [/^Later line check · ([\d:]+ [AP]M ET), (late|evening|relay)$/, m => `Revisión posterior de línea · ${m[1]}, ${{ late: 'tardía', evening: 'tarde', relay: 'relevo' }[m[2]]}`],
    [/^Desk projection ([\d.]+) (.+?) \(model ([\d.]+)\) · (Over|Under) ([\d.]+) (.+?) at ([+\-−]?\d+) · rated (\w+)$/, m => `Proyección de la mesa ${m[1]} ${m[2]} (modelo ${m[3]}) · ${m[4]} ${m[5]} ${m[6]} a ${m[7]} · nota ${m[8]}`],
    [/^(.+) to win$/, m => `${m[1]} a ganar`], [/^(.+) allows$/, m => `${m[1]} permite`], [/^(\S+) wins$/, m => `Gana ${m[1]}`], [/^(\S+) scores$/, m => `${m[1]} anota`],
    [/^(\S+) healthier$/, m => `${m[1]} más sano`], [/^(.+) playing$/, m => `${m[1]} juega`], [/^rated (AAA|AA|A|BBB|BB|B|C)$/, m => `nota ${m[1]}`], [/^rated HOLD$/, () => 'en espera'],
    [new RegExp('^(@|vs) (\\S+) · (' + DK + ') ([\\d:]+ [AP]M)$'), m => `${m[1]} ${m[2]} · ${DAY[m[3]]} ${m[4]}`],
    [new RegExp('^(?:(' + DK + '), )?(' + MK + ') (\\d+)(?: to (\\d+))?(?: · ([\\d:]+ [AP]M))?(?: · (Outdoors|Dome|Retractable roof))?( finals)?$'), m =>
      (m[7] ? 'Finales del ' : '') + (m[1] ? DAY[m[1]] + ', ' : '') + m[3] + (m[4] ? ' a ' + m[4] : '') + ' de ' + MON[m[2]] + (m[5] ? ' · ' + m[5] : '') + (m[6] ? ' · ' + ROOF[m[6]] : '')],      // v4.22.1: day before month, the Spanish way
    [new RegExp('^(' + MK + ') (\\d+), ([\\d:]+ [AP]M)$'), m => `${m[2]} de ${MON[m[1]]}, ${m[3]}`], [/^Today ([\d:]+\s?[AaPp]\.?\s?[Mm]\.?)$/, m => `Hoy ${m[1]}`],
    [/^(\d{1,2} [a-zñ.]+) to (\d{1,2})$/i, m => `${m[1]} a ${m[2]}`],
    [/^(\d{1,2} [a-zñ.]+) to (\d{1,2} [a-zñ.]+)$/i, m => `${m[1]} a ${m[2]}`],
    [new RegExp('^(' + MK + ') (\\d+) to (' + MK + ') (\\d+)$'), m => `${m[2]} de ${MON[m[1]]} a ${m[4]} de ${MON[m[3]]}`],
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
  /* ==========================================================================
     v4.22.0 Spanish finished inside tickets, case files, the memo, the Board, Record, Games, Research, Sim, the Stress test and
     the college pages. Same three mechanisms as above: ES2 is text as shown (# for a number), RX2 is text that carries a name,
     SX2 is one sentence of a paragraph built from several. Over, Under, Parlay, Spread and Moneyline stay in English.
     ========================================================================== */
  const ES2 = {
    /* the Desk, v4.22.0 */
    "Model's chance": 'Prob. del modelo', 'Model projection': 'Proyección del modelo',
    "Books' projection": 'Proyección de las casas', 'Desk projection': 'Proyección de la mesa', 'More figures': 'Más cifras', 'Close the case file': 'Cerrar el expediente',
    'The last # settled': 'Los últimos # resueltos', 'See the full record: all # settled tickets': 'Ver el récord completo: los # boletos resueltos', 'Show fewer': 'Mostrar menos',
    'Show all # closest calls': 'Mostrar los # casos más reñidos', 'Show all # line moves': 'Mostrar los # movimientos de línea', 'Last graded card': 'Última cartelera calificada',
    'Last night': 'Anoche', 'Yesterday': 'Ayer', 'Tonight': 'Esta noche', 'Today': 'Hoy', 'and # more': 'y # más',
    'The next card posts with the late morning run, about # AM Eastern. A night with no bet is a normal night.': 'La próxima cartelera sale con la corrida de media mañana, cerca de las # AM del Este. Una noche sin apuesta es una noche normal.',
    "Today's run is in and made no bet that is still open. A night with no bet is a normal night.": 'La corrida de hoy ya salió y no dejó ninguna apuesta abierta. Una noche sin apuesta es una noche normal.',
    'Desk record': 'Récord de la mesa', 'Every ticket the desk has logged, graded from the box score. Paper only.': 'Cada boleto que la mesa ha registrado, calificado con el box score. Solo en papel.',
    '# ticket is still open: see the card': '# boleto sigue abierto: ver la cartelera', '# tickets are still open: see the card': '# boletos siguen abiertos: ver la cartelera',
    'Leans are the exception to the #-point bar: on a day nothing clears it, the desk logs its top one or two edges of # point or more at a quarter unit, so a lean can sit below the bar while a smaller edge here is passed.':
      'Los leans son la excepción a la barra de # puntos: el día que nada la supera, la mesa registra sus una o dos mejores ventajas de # punto o más a un cuarto de unidad, así que una tendencia puede quedar bajo la barra mientras aquí se descarta una ventaja menor.',
    'PLAY BY PLAY': 'JUGADA A JUGADA', 'ANALYST': 'ANALISTA', 'On air': 'Al aire', '. Press to flip.': '. Pulsa para voltear.', '. Open the memo.': '. Abrir el memo.',
    'Evening pass runs about # PM': 'La corrida de la tarde sale cerca de las # PM', 'Evening pass due by # PM': 'La corrida de la tarde debe salir antes de las # PM', 'Evening pass did not run today': 'La corrida de la tarde no salió hoy',
    /* ticket heads and case file sentences that had no Spanish */
    'A lean at a quarter unit, logged so the day has a bet.': 'Un lean a un cuarto de unidad, registrado para que el día tenga una apuesta.', 'A price play.': 'Una jugada de precio.', 'A model play.': 'Una jugada de modelo.',
    'Price and model agree.': 'El precio y el modelo coinciden.', 'A thin one.': 'Una ajustada.', 'A small price gap and a small model lean add up to just enough.': 'Una pequeña diferencia de precio y una pequeña inclinación del modelo suman lo justo.',
    'The ticket is void, as a book would void it.': 'El boleto queda anulado, como lo anularía una casa.', 'He played after being listed out, so the ticket stands and is graded.': 'Jugó después de aparecer como fuera, así que el boleto sigue en pie y se califica.',
    /* the Board, v4.22.0 */
    'Value on paper, not a desk pick': 'Valor en papel, no es pick de la mesa', 'The price looks good on paper, but these did not pass every test the desk bets by. Its tickets are on the Desk.': 'El precio se ve bien en papel, pero no pasaron todas las pruebas de la mesa. Sus boletos están en la Mesa.', 'Watch, edge too thin to bet': 'Seguir, ventaja muy corta para apostar', 'Pass, no value at this price': 'Pasar, sin valor a este precio', 'No book line yet': 'Aún sin línea de casa',
    'Top graded, not picks.': 'Los mejor calificados, no son picks.', 'Watch list, not picks.': 'Lista de seguimiento, no son picks.',
    'No row here clears the bar the desk bets at, so none is called a pick. They are in grade order, best first.': 'Ninguna fila supera la barra con la que apuesta la mesa, así que a ninguna se le llama pick. Van en orden de nota, la mejor primero.',
    'Every row at the top is on hold: the model is too far from the books to trust without checking the news.': 'Todas las filas de arriba están en espera: el modelo está demasiado lejos de las casas para confiar sin revisar las noticias.',
    'Spotlight: the top of the board': 'En foco: lo más alto del tablero', 'Mock draft, by projection': 'Draft simulado, por proyección', 'The pick is in': 'El pick está listo', 'Top graded, no pick': 'Mejor calificados, sin pick',
    'Waiting on a book line': 'Esperando la línea de una casa', '· ordered by projection': '· ordenados por proyección', '· enter your book\'s line to grade it': '· ingresa la línea de tu casa para calificarla',
    'waiting on the books': 'esperando a las casas', 'A to Z': 'De la A a la Z', 'Chance to score': 'Prob. de anotar', 'Does not': 'No anota', 'scored in # of #': 'anotó en # de #', '# to score': '# de anotar', 'over in # of #': 'over en # de #', 'of #': 'de #',
    'At least one rushing or receiving touchdown. Fair price #.': 'Al menos un touchdown por tierra o por recepción. Precio justo #.',
    'Every prop has a fair line, but none is graded until a book price lands with the late morning pull. Tap any prop to enter your book\'s line and the desk grades it AAA to C on the spot.': 'Cada prop tiene una línea justa, pero ninguno recibe nota hasta que llega el precio de una casa con la consulta de media mañana. Toca cualquier prop para ingresar la línea de tu casa y la mesa lo califica de AAA a C al instante.',
    /* the credit memo */
    'Outcome distribution · drag the line': 'Distribución de resultados · arrastra la línea', 'How the number is built': 'Cómo se arma el número', 'Every book\'s price': 'El precio de cada casa',
    'Matchup and team share factor': 'Factor de duelo y de participación en el equipo', 'Calibration from backtest': 'Calibración con pruebas históricas', 'Then calibrated from backtest': 'Luego calibrado con pruebas históricas', 'His target share': 'Su participación en objetivos',
    'Log Over to book': 'Registrar Over en tu libro', 'Log Under to book': 'Registrar Under en tu libro', 'Log Yes to book': 'Registrar Sí en tu libro', 'Log No to book': 'Registrar No en tu libro',
    'The model alone, until a book line is entered.': 'Solo el modelo, hasta que se ingrese la línea de una casa.', 'Showing the model fair line. Enter the book line and odds, or drag the marker, to get a rating.': 'Se muestra la línea justa del modelo. Ingresa la línea y el precio de la casa, o arrastra el marcador, para obtener una nota.',
    'Enter the book price for Yes to get a rating.': 'Ingresa el precio de la casa para el Sí y obtén una nota.', 'The outcome chart shows the model alone.': 'El gráfico de resultados muestra solo el modelo.',
    'Fewer than two other books quote it, so the desk will not bet it.': 'Menos de dos casas más lo cotizan, así que la mesa no lo apuesta.',
    'Small number under each price: the desk\'s expected value per # at that book\'s own line, on the desk\'s number.': 'Número pequeño bajo cada precio: el valor esperado de la mesa por cada # en la línea de esa casa, con el número de la mesa.',
    'Green is the best payout on each side among the sportsbooks.': 'En verde, el mejor pago de cada lado entre las casas de apuestas.', 'Exchanges are shown for reference; the desk does not bet them.': 'Los mercados de intercambio se muestran como referencia; la mesa no apuesta en ellos.',
    'Distribution of outcomes': 'Distribución de resultados', 'Recent games against the line': 'Juegos recientes contra la línea',
    /* parlay */
    '# LEGS ON THE BELT': '# SELECCIONES EN LA BANDA', '# LEG ON THE BELT': '# SELECCIÓN EN LA BANDA', 'READY TO PACK': 'LISTO PARA ARMAR', 'Press lever. Pull down to pack the parlay.': 'Palanca de la prensa. Tira hacia abajo para armar el parlay.',
    /* stress test */
    '# without · # with': '# sin él · # con él', '# in · # out · # change by you': '# dentro · # fuera · # cambio tuyo', '# in · # out · # changes by you': '# dentro · # fuera · # cambios tuyos', 'Rest of the roster (# players)': 'Resto de la plantilla (# jugadores)',
    'When it actually happened': 'Cuando pasó de verdad', 'Sat by you': 'Lo sentaste tú', 'minutes to hand out. Here is where the desk sends them.': 'minutos por repartir. Aquí es donde la mesa los manda.',
    'targets and carries to hand out. Here is where the desk sends them.': 'objetivos y acarreos por repartir. Aquí es donde la mesa los manda.',
    "Held back: in past games about a fifth of a missing player's minutes went to players outside the rotation": 'Retenido: en juegos pasados cerca de una quinta parte de los minutos de un ausente fue a jugadores fuera de la rotación',
    'Held back: not every freed touch goes to a listed teammate': 'Retenido: no todo toque liberado va a un compañero de la lista', 'He missed': 'Se perdió', "of this club's games in the ## and ## seasons. In those games, per game:": 'de los juegos de este equipo en las temporadas ## y ##. En esos juegos, por juego:',
    'not in the desk lineup': 'no está en la alineación de la mesa', 'His # minutes go to the men still in.': 'Sus # minutos van a los que siguen dentro.', 'His targets and carries go to the men still in.': 'Sus objetivos y acarreos van a los que siguen dentro.',
    'No games without him for this club in the # and # regular seasons, so there is nothing to check the shift against.': 'No hay juegos sin él para este equipo en las temporadas regulares # y #, así que no hay con qué comparar el cambio.',
    'Where his min go': 'A dónde van sus minutos', 'Where his touches go': 'A dónde van sus toques',
    /* sim */
    'Spread from the same inputs, so near # by design': 'Spread con los mismos datos, así que cerca de # por diseño', "No book lines yet for this game: sim lines at each player's median": 'Aún sin líneas de casas para este juego: líneas del sim en la mediana de cada jugador',
    'Sim only, no book line': 'Solo sim, sin línea de casa', "No book line yet: the sim's own median": 'Aún sin línea de casa: la mediana del propio sim', '# to #': '# a #', 'Hour by hour': 'Hora por hora',
    /* record: games and model */
    'the side the spread moved toward, after it moved': 'el lado hacia el que se movió el spread, después de moverse', '## · the value was early': '## · el valor estaba temprano', 'Our ratings #+ off the opener': 'Nuestros ratings a #+ de la apertura',
    'Our ratings #+ off, bet at the opener': 'Nuestros ratings a #+, apostado en la apertura', 'Moves of #+ points, at the close': 'Movimientos de #+ puntos, al cierre', 'no better than a coin flip at calling moves': 'no mejor que una moneda al aire para anticipar movimientos',
    'moves of #+ points': 'movimientos de #+ puntos', 'an early read on where the number is going': 'una lectura temprana de hacia dónde va el número', 'at the close the same picks went ##': 'al cierre los mismos picks fueron ##',
    'nfelo plays at the close, all years': 'jugadas de nfelo al cierre, todos los años', 'nfelo plays at the opener': 'jugadas de nfelo en la apertura', 'Underdog after the favourite is pushed through #': 'El no favorito después de que empujan al favorito más allá de #',
    'the hook matters for price, not for picking a side': 'el medio punto importa para el precio, no para elegir un lado', 'opening totals on file since #': 'totales de apertura en archivo desde #', '## · the one venue effect': '## · el único efecto de sede',
    'Home team against the spread, in domes': 'Equipo local contra el spread, en domos', 'model / books, from # graded lines': 'modelo / casas, de # líneas calificadas', 'no line on file yet': 'aún sin línea en archivo',
    'Wins and losses take hundreds of bets to mean anything. Whether the price taken beat the closing price shows up in weeks. Tracked on # bets so far.': 'Las ganadas y perdidas necesitan cientos de apuestas para significar algo. Si el precio tomado le ganó al precio de cierre se ve en semanas. Seguido en # apuestas hasta ahora.',
    'A quarter unit to two units, set by the grade before the bet, never after a result. No doubling after a loss and no extra bets to get even.': 'De un cuarto de unidad a dos unidades, fijado por la nota antes de la apuesta, nunca después de un resultado. No se dobla tras una pérdida ni se hacen apuestas extra para emparejar.',
    'Even a real edge has long losing runs. Professionals keep the roll apart from living money for that reason.': 'Hasta una ventaja real tiene rachas largas de pérdidas. Por eso los profesionales separan ese fondo del dinero para vivir.',
    'The desk takes each side at whichever of seven books pays the most for it (since Nov #; Hard Rock only before). Shopping alone was worth about # cents a dollar on the same lines last season. The lever is still to pass unless a price is out of line with the other books, or the model disagrees about one player by more than it does about the rest.':
      'La mesa toma cada lado en la casa, de siete, que más paga por él (desde el # de nov; antes solo Hard Rock). Solo comparar precios valió cerca de # centavos por dólar en las mismas líneas la temporada pasada. La palanca sigue siendo pasar, salvo que un precio esté fuera de línea con las otras casas o que el modelo difiera sobre un jugador más de lo que difiere sobre el resto.',
    "The bar is # graded bets with closing line value above zero and a hit rate above break even. Today: # graded bets and # graded sides in the audit, which so far show the desk about level with a coin flip against Hard Rock's own line. That is not an edge yet.":
      'La barra son # apuestas calificadas con valor de línea de cierre sobre cero y una tasa de acierto sobre el punto de equilibrio. Hoy: # apuestas calificadas y # lados calificados en la auditoría, que hasta ahora muestran a la mesa más o menos a la par de una moneda al aire contra la propia línea de Hard Rock. Eso todavía no es una ventaja.',
    'Status column outside the page': 'Columna de estado fuera de la página', '# minutes × his rate': '# minutos × su ritmo', 'what # books imply': 'lo que implican # casas', 'Tested and left out:': 'Probado y descartado:',
    'Film: how one number is made, from the box score to the price': 'Película: cómo se hace un número, del box score al precio',
    /* your book: the effects list */
    'In a credit memo, ten thousand balls fall through pegs and pile into the outcome curve, with the book line as the gate.': 'En un memo de crédito, diez mil bolas caen entre clavijas y se apilan en la curva de resultados, con la línea de la casa como compuerta.',
    'Changing tabs turns the camera from one room to the next instead of sliding a sheet.': 'Cambiar de pestaña gira la cámara de una sala a la siguiente en vez de deslizar una hoja.',
    'Split-flap digits that really flip, LED glow, and glare that moves across the glass as you scroll or tilt.': 'Dígitos de paletas que de verdad voltean, brillo LED y un reflejo que cruza el vidrio al deslizar o inclinar.',
    'Spotlight cards have thickness and tilt under your finger. A grades carry a foil sheen.': 'Las tarjetas en foco tienen grosor y se inclinan bajo tu dedo. Las notas A llevan un brillo metálico.',
    'Tickets can be picked up, dragged and flicked, and settle back like paper. Settled tickets stack on a spike.': 'Los boletos se pueden levantar, arrastrar y lanzar, y vuelven a su sitio como papel. Los boletos resueltos se apilan en un pincho.',
    'Live flame on hot numbers and frost that creeps over cold cards. Wipe the frost off with a finger.': 'Llama viva en los números calientes y escarcha que avanza sobre las tarjetas frías. Quita la escarcha con un dedo.',
    'Pull the lever on the parlay press yourself. Sparks and a jolt when the ram lands.': 'Tira tú mismo de la palanca de la prensa de parlays. Chispas y una sacudida cuando cae el pistón.',
    'Unfolding the phone opens the app like a case, with a soft crease at the hinge.': 'Al desplegar el teléfono la app se abre como un estuche, con un pliegue suave en la bisagra.',
    'The Sim replay cuts between camera angles and slows down for the deciding score.': 'La repetición del Sim corta entre ángulos de cámara y baja la velocidad en la anotación decisiva.',
    "Last night's tickets are stamped one by one while the units counter rolls. Paid tickets land on a brass spike.": 'Los boletos de anoche se sellan uno por uno mientras gira el contador de unidades. Los pagados caen en un pincho de latón.',
    'Line-move charts draw in ink and ring a move through # or #. Rain and wind show on the NFL weather sheet. Keys press down and warm up.': 'Los gráficos de movimiento de línea se dibujan en tinta y marcan con un aro un cruce por # o #. La lluvia y el viento aparecen en la hoja del clima de la NFL. Las teclas se hunden y se calientan.',
  };
  Object.assign(ES2, {
    /* games */
    "the line's favourite · our ratings #": 'el favorito de la línea · nuestros ratings #', '## our ratings vs the line': '## nuestros ratings contra la línea', 'No side on this pull is # or better to win with # of value.': 'Ningún lado en esta consulta tiene # o más de ganar con # de valor.',
    'lines at midday': 'líneas al mediodía', "Our ratings · the books' spread comes with the midday pull": 'Nuestros ratings · el spread de las casas llega con la consulta del mediodía', 'Our ratings · no market total yet': 'Nuestros ratings · aún sin total de mercado',
    'up #': 'subió #', 'down #': 'bajó #', 'Out · OT': 'Fuera · OT', 'Out · TE': 'Fuera · TE', 'Out · QB': 'Fuera · QB', 'Out · WR': 'Fuera · WR', 'Out · G': 'Fuera · G', 'Out · RB': 'Fuera · RB', 'Out · C': 'Fuera · C', 'Out · T': 'Fuera · T',
    '# of # outdoor games have weather worth a look:': '# de # juegos al aire libre tienen un clima que vale la pena mirar:', 'Roof or no forecast': 'Techo o sin pronóstico', 'Rain, snow or storms': 'Lluvia, nieve o tormentas', 'Wind #+ or gusts #+': 'Viento #+ o ráfagas #+',
    'at': 'en', 'The weather outside. It only matters if the roof is open.': 'El clima afuera. Solo importa si el techo está abierto.', 'Roof closed. Weather is not a factor.': 'Techo cerrado. El clima no influye.',
    '# sims · the roughest forecast of the week': '# sims · el pronóstico más duro de la semana', 'share of sims under the total': 'parte de los sims por debajo del total', 'half of sims land # to #': 'la mitad de los sims cae entre # y #',
    'Tested on the games on file · since #': 'Probado con los juegos en archivo · desde #', 'What this weather has meant': 'Lo que ha significado este clima', 'wind as recorded at the game': 'viento registrado en el juego', 'The same, since #': 'Lo mismo, desde #',
    'the last few seasons only': 'solo las últimas temporadas', 'the comparison group': 'el grupo de comparación', 'How to read it.': 'Cómo leerlo.', 'Display only.': 'Solo visual.',
    'Rain, snow and cold have no tested record here: the schedule file keeps wind and temperature for past games, not rain. Treat those tints as a heads-up, not as a signal.': 'La lluvia, la nieve y el frío no tienen aquí un récord probado: el archivo del calendario guarda viento y temperatura de juegos pasados, no lluvia. Toma esos tonos como un aviso, no como una señal.',
    'Weather does not change any projection, price or pick on this page, and NFL bets stay paused.': 'El clima no cambia ninguna proyección, precio ni pick en esta página, y las apuestas de NFL siguen en pausa.',
    "The forecast is Open-Meteo's, taken at the stadium for the four hours from kickoff. Temperature and wind are the average of those hours; gusts and the chance of rain are the highest of them. The labels follow fixed rules: rain at a # chance, showers possible at #, breezy at # mph, windy at # mph or # mph gusts, very windy at # mph or # mph gusts, freezing at #°. For a retractable or covered building the numbers are the weather outside, shown in grey, because whether a roof is open is decided on the day and is not known here.":
      'El pronóstico es de Open-Meteo, tomado en el estadio para las cuatro horas desde el kickoff. La temperatura y el viento son el promedio de esas horas; las ráfagas y la probabilidad de lluvia son las más altas de ellas. Las etiquetas siguen reglas fijas: lluvia con # de probabilidad, posibles chubascos con #, brisa con # mph, ventoso con # mph o ráfagas de # mph, muy ventoso con # mph o ráfagas de # mph, helado a #°. En un estadio retráctil o cubierto los números son el clima de afuera, en gris, porque si el techo se abre se decide ese día y aquí no se sabe.',
    'What the colours mean': 'Qué significan los colores', 'Sims for the worst weather game': 'Sims del juego con peor clima',
    /* research room */
    'times he went over # in his last # games. A count, not a chance.': 'veces que superó # en sus últimos # juegos. Un conteo, no una probabilidad.', 'Off the bench': 'Desde la banca', 'On the tape': 'En la cinta', 'props with a line on file': 'props con línea en archivo',
    'over in #+ of the last #': 'over en #+ de los últimos #', 'over in # or fewer of the last #': 'over en # o menos de los últimos #', 'streak and desk lean the same way': 'la racha y la mesa se inclinan igual', 'Trends by split': 'Tendencias por situación',
    "with #+ games in tonight's spots": 'con #+ juegos en las situaciones de esta noche', '#+ points above his usual': '#+ puntos sobre lo habitual', '#+ points below his usual': '#+ puntos bajo lo habitual', 'Players on file': 'Jugadores en archivo',
    'The bet': 'La apuesta', 'Every split': 'Cada situación', 'Back to back': 'Noches seguidas', 'Hard Rock A or B': 'Hard Rock A o B', 'priced at or better than the books': 'con precio igual o mejor que las casas', 'Hard Rock line out of step': 'línea de Hard Rock fuera de paso',
    'Best at Hard Rock': 'Mejor en Hard Rock', 'Its under vs books': 'Su under contra las casas', 'Its over vs books': 'Su over contra las casas', 'Grid, every market': 'Cuadrícula, todos los mercados',
    'Alignment matchups, receiver against cornerback, coverage scheme by defense.': 'Duelos por alineación, receptor contra esquinero, esquema de cobertura por defensa.',
    "Each split is his own games, up to the last # across this season and last. Splits overlap and samples are small: four games in a spot is a hint, not a pattern. The book sees the same games. A split that agrees with the desk's lean is worth more than one that stands alone.":
      'Cada situación son sus propios juegos, hasta los últimos # entre esta temporada y la pasada. Las situaciones se cruzan y las muestras son pequeñas: cuatro juegos en una situación son una pista, no un patrón. La casa ve los mismos juegos. Una situación que coincide con la inclinación de la mesa vale más que una que va sola.',
    "Each bar is one of his last ten games, oldest on the left, with the opponent under it; the dashed line is tonight's line, and a bar that clears it is lit.": 'Cada barra es uno de sus últimos diez juegos, el más antiguo a la izquierda, con el rival debajo; la línea punteada es la línea de esta noche, y la barra que la supera se enciende.',
    'The book has seen the same ten games and set the line with them in mind, so a streak on its own is not an edge.': 'La casa vio los mismos diez juegos y puso la línea pensando en ellos, así que una racha por sí sola no es una ventaja.',
    'The desk column is the chance after the model and the other books are weighed.': 'La columna de la mesa es la probabilidad después de pesar el modelo y las otras casas.', 'Where the streak and the desk disagree, open the memo before leaning on either.': 'Donde la racha y la mesa no coinciden, abre el memo antes de apoyarte en cualquiera.',
    'On points and threes, the line under the facts shows what sits under the streak: his shots and his shooting over the last ten against his last sixty games.': 'En puntos y triples, la línea bajo los datos muestra lo que hay detrás de la racha: sus tiros y su puntería en los últimos diez frente a sus últimos sesenta juegos.',
    'More shots is a change in role.': 'Más tiros es un cambio de rol.', 'Shooting far above his own norm usually fades and far below usually recovers, and since v# the model prices that in.': 'Una puntería muy por encima de su norma suele bajar y muy por debajo suele recuperarse, y desde la v# el modelo ya lo incluye en el precio.',
    'NFL marks can reach back into last season.': 'Las marcas de NFL pueden llegar hasta la temporada pasada.',
    "A: Hard Rock's better side is at least # points better than the other books' fair price. B: better than fair. C: a normal margin, about what a # side costs. D: a heavy margin. F: well out of line. Off market: Hard Rock's line implies a number more than # from the other books, or sits # or more off their middle line. Green chip: the best over across the books; blue: the best under. A grade is about price, not about whether the bet wins, and it does not change the desk's picks.":
      'A: el mejor lado de Hard Rock es al menos # puntos mejor que el precio justo de las otras casas. B: mejor que justo. C: un margen normal, más o menos lo que cuesta un lado a #. D: un margen pesado. F: muy fuera de línea. Fuera de mercado: la línea de Hard Rock implica un número a más de # de las otras casas, o está a # o más de su línea media. Ficha verde: el mejor over entre las casas; azul: el mejor under. Una nota habla del precio, no de si la apuesta gana, y no cambia los picks de la mesa.',
    '# of games': '# de los juegos', 'No NFL lines on file for this slate yet. They land with the late morning pull, or enter a book line on the Board and the prop shows up here.': 'Aún no hay líneas de NFL en archivo para esta cartelera. Llegan con la consulta de media mañana, o ingresa la línea de una casa en el Tablero y el prop aparece aquí.',
    'No NBA lines on file for this slate yet. They land with the late morning pull, or enter a book line on the Board and the prop shows up here.': 'Aún no hay líneas de NBA en archivo para esta cartelera. Llegan con la consulta de media mañana, o ingresa la línea de una casa en el Tablero y el prop aparece aquí.',
    "No NFL props with a line and enough games in tonight's spots yet.": 'Aún no hay props de NFL con línea y suficientes juegos en las situaciones de esta noche.', 'Anytime touchdown: who scores, and how often': 'Touchdown en cualquier momento: quién anota y qué tan seguido',
    "Share of team's looks": 'Parte de las oportunidades del equipo', 'TDs a game the opponent allows his role': 'TD por juego que el rival le permite a su rol', 'First touchdown of the game': 'Primer touchdown del juego', 'Touches on the first two drives': 'Toques en las dos primeras series',
    "Share of team's early touches": 'Parte de los primeros toques del equipo', 'No book lines on file for the NFL slate yet.': 'Aún no hay líneas de casas en archivo para la cartelera de NFL.', 'No book lines on file for the NBA slate yet.': 'Aún no hay líneas de casas en archivo para la cartelera de NBA.',
    'Market grades fill in with the late morning pull, when all seven books are read.': 'Las notas de mercado se llenan con la consulta de media mañana, cuando se leen las siete casas.', 'Who gets the ball inside the #': 'Quién recibe el balón dentro de la #',
    "A trip is a drive that ran a play from the # or closer. Share is his looks over the team's looks in the games he played.": 'Un viaje es una serie con una jugada desde la # o más cerca. La parte es sus oportunidades sobre las del equipo en los juegos que jugó.',
    'How each team chooses to play': 'Cómo elige jugar cada equipo', 'League low to high': 'Liga, de menor a mayor', 'Pass rate, score and clock neutral': 'Tasa de pase, con marcador y reloj neutrales', 'Seconds of possession a play': 'Segundos de posesión por jugada',
    'Play action on dropbacks': 'Play action en jugadas de pase', 'Motion at the snap': 'Movimiento al snap', 'Goes for it on #th and # or less': 'Se la juega en #.ª y # o menos', 'Defense: men in the box against the run': 'Defensa: hombres en la caja contra la carrera',
    'Pass protection against the rush': 'Protección de pase contra la presión', 'Blitz rate faced, and sent': 'Tasa de blitz que enfrenta y que manda', 'Run blocking against the front': 'Bloqueo de carrera contra el frente', 'Yards before contact': 'Yardas antes del contacto',
    'Stuffed for no gain': 'Frenado sin ganancia', 'Runs of # or more': 'Carreras de # o más', 'His looks came with another club': 'Sus oportunidades fueron con otro equipo',
    'Rushing and receiving touchdowns only. A red zone look is a carry or a target from the # or closer. The fair price is the model\'s own, before any book line: compare it with the anytime price your book shows, and expect the book to shade every name.':
      'Solo touchdowns por tierra y por recepción. Una oportunidad en zona roja es un acarreo o un objetivo desde la # o más cerca. El precio justo es el del propio modelo, antes de cualquier línea de casa: compáralo con el precio de anotar en cualquier momento que muestra tu casa, y cuenta con que la casa recorta cada nombre.',
    'First TDs counts games where he scored the first offensive touchdown by either team. A touch is a carry or a target. The sample is small by nature: nine or ten games, one first score each. Read the early touches, which repeat, before the count, which mostly does not.':
      'Primeros TD cuenta los juegos en que anotó el primer touchdown ofensivo de cualquiera de los dos equipos. Un toque es un acarreo o un objetivo. La muestra es pequeña por naturaleza: nueve o diez juegos, una primera anotación en cada uno. Mira los primeros toques, que se repiten, antes que el conteo, que casi nunca lo hace.',
    'Each column is a lane, seen from behind the offense. The bar is how much of his running goes that way. Under it: his yards a carry in that lane, then what this defense allows there and where that ranks (rank # allows the most). League average: left #, middle #, right #. Scrambles are left out. Backs need # charted runs to appear, anyone else #.':
      'Cada columna es un carril, visto desde atrás de la ofensiva. La barra es cuánto de su carrera va por ahí. Debajo: sus yardas por acarreo en ese carril, luego lo que esta defensa permite ahí y en qué puesto queda (el puesto # es el que más permite). Promedio de la liga: izquierda #, centro #, derecha #. Las escapadas del quarterback quedan fuera. Un corredor necesita # carreras registradas para aparecer, cualquier otro #.',
    "Counts are a game. Shares are his part of the team's total in the games he played, inside the period picked. A back whose share climbs in the second half is the one closing games; a receiver whose share lives in the first quarter is scripted in.":
      'Los conteos son por juego. Las partes son su porción del total del equipo en los juegos que jugó, dentro del periodo elegido. Un corredor cuya parte sube en la segunda mitad es el que cierra los juegos; un receptor cuya parte vive en el primer cuarto está en el guion inicial.',
    'A game, except rates. Rank # is the best at it for the side shown, and a column header sorts by it. The two teams in the fixture are shaded. On the defense side each figure is what that defense gives up, apart from sacks, pressure, QB hits, interceptions, turnovers and stuffs, which it creates. Depth of target, deep throws and blitz rate are styles, not grades, so they carry no colour. Explosive: a pass of # or a run of #.':
      'Por juego, salvo las tasas. El puesto # es el mejor en eso para el lado mostrado, y el encabezado de una columna ordena por ella. Los dos equipos del partido van sombreados. Del lado defensivo cada cifra es lo que esa defensa permite, salvo capturas, presión, golpes al QB, intercepciones, pérdidas y frenadas, que son las que genera. La profundidad del objetivo, los pases profundos y la tasa de blitz son estilos, no notas, así que no llevan color. Explosiva: un pase de # o una carrera de #.',
    'Each rank is # for the best at it on that side of the ball. The edge stamp names a side when the two ranks sit ten or more places apart. The coverage table is as close as free data gets to a receiver against cornerback sheet: it shows what each defender has given up when targeted, as charted by Pro Football Reference, not who he will line up across from.':
      'Cada puesto es # para el mejor en eso de ese lado del balón. El sello de ventaja nombra un lado cuando los dos puestos están a diez o más lugares. La tabla de cobertura es lo más cerca que llegan los datos gratuitos a una hoja de receptor contra esquinero: muestra lo que cada defensor ha permitido cuando le lanzan, según Pro Football Reference, no frente a quién se va a alinear.',
    /* college */
    'GAME OF THE DAY': 'JUEGO DEL DÍA', 'On this page': 'En esta página', 'ratings only': 'solo ratings', "The model's number · the book's spread comes with the late morning pull": 'El número del modelo · el spread de la casa llega con la consulta de media mañana',
    'projection only, no totals picks': 'solo proyección, sin picks de totales', 'The college desk': 'La mesa universitaria', 'No paper picks yet': 'Aún sin picks en papel', 'All # games on the slate': 'Los # juegos de la cartelera', 'The record and the method': 'El récord y el método',
    'Hard Rock’s college lines come with the late morning pull. Picks are logged then, once, and never changed.': 'Las líneas universitarias de Hard Rock llegan con la consulta de media mañana. Los picks se registran entonces, una vez, y nunca se cambian.',
    'Paper picks are home-court games where the model is # or more points off Hard Rock’s first spread of the day. Each is logged once at that line, one unit, and never changed. The college model is still in testing and nothing here is staked.':
      'Los picks en papel son juegos en cancha propia donde el modelo está a # puntos o más del primer spread del día en Hard Rock. Cada uno se registra una vez en esa línea, una unidad, y nunca se cambia. El modelo universitario sigue en pruebas y aquí no se apuesta nada.',
    'the favourite # · # games': 'el favorito # · # juegos', 'the closing line #': 'la línea de cierre #', '# games to come · tracked, no stake': '# juegos por venir · seguido, sin apuesta', "Regulars who did not play in the team's last game · the model counts them as doubtful": 'Habituales que no jugaron el último partido del equipo · el modelo los cuenta como dudosos',
    'Every Division I game on the slate with the model’s projected score, spread, total and chance to win. A game tagged “off” sits # or more points from the book’s spread. Totals are projections only and are never picked.':
      'Cada juego de División I en la cartelera con el marcador proyectado del modelo, spread, total y probabilidad de ganar. Un juego marcado “off” está a # puntos o más del spread de la casa. Los totales son solo proyecciones y nunca se eligen.',
    'How it tested.': 'Cómo salió en las pruebas.', '# lines priced · # games with props · tracked, no stake': '# líneas con precio · # juegos con props · seguido, sin apuesta', 'By game': 'Por juego', 'Where the testing stands': 'Cómo van las pruebas', 'How the player model works': 'Cómo funciona el modelo de jugadores',
    'The model.': 'El modelo.', 'What is not known.': 'Lo que no se sabe.', 'Whether it beats the books. That is still being tested, and nothing here is staked or reaches the desk.': 'Si les gana a las casas. Eso todavía se está probando, y aquí nada se apuesta ni llega a la mesa.',
    "No college props are on file for today yet. Books post them on game day, for the bigger games. Until the next pull, these are the model's own numbers for today's ranked games.": 'Aún no hay props universitarios en archivo para hoy. Las casas los publican el día del juego, para los juegos más grandes. Hasta la próxima consulta, estos son los números del propio modelo para los juegos clasificados de hoy.',
    'Each card shows the side the player model leans at the books’ line, its chance, a fair price and every book’s number. A tag marks lines where the model and the books are # or more apart. College props are still in testing and nothing here is staked.':
      'Cada tarjeta muestra el lado al que se inclina el modelo de jugadores en la línea de las casas, su probabilidad, un precio justo y el número de cada casa. Una etiqueta marca las líneas donde el modelo y las casas están a # o más. Los props universitarios siguen en pruebas y aquí no se apuesta nada.',
    "Each player's minutes and his points, rebounds, assists and threes per minute, weighted to recent games and pulled toward last season early on, then scaled by how many points the team model expects his team to score tonight. The over and under chances come from a count curve fitted on six past seasons.":
      'Los minutos de cada jugador y sus puntos, rebotes, asistencias y triples por minuto, con más peso en los juegos recientes y acercados a la temporada pasada al inicio, luego ajustados por cuántos puntos espera el modelo de equipos que anote su equipo esta noche. Las probabilidades de over y under salen de una curva de conteos ajustada con seis temporadas pasadas.',
    "On two seasons held back, its points number missed by # and # a game, against # and # for a player's plain season average. That is better, by about one part in seventy. Its over chances for points were off by up to # points in a hundred at the extremes, even after one correction, so treat a big gap on points with care. Rebounds and assists were closer.":
      'En dos temporadas apartadas, su número de puntos falló por # y # por juego, frente a # y # del simple promedio de temporada de un jugador. Eso es mejor, por cerca de una parte en setenta. Sus probabilidades de over en puntos se desviaron hasta # puntos de cada cien en los extremos, incluso después de una corrección, así que trata con cuidado una diferencia grande en puntos. Rebotes y asistencias quedaron más cerca.',
    '# of #': '# de #', 'First line of the day, one unit a pick, no stake': 'Primera línea del día, una unidad por pick, sin apuesta', 'How it is scored': 'Cómo se califica', '# · # units at the prices logged': '# · # unidades a los precios registrados',
    '# points on average after the pick': '# puntos en promedio después del pick', '# · # of # picks · needs #': '# · # de # picks · necesita #', '# games · the favourite #': '# juegos · el favorito #', 'the closing line # · lower is better': 'la línea de cierre # · menos es mejor',
    '# · home-court games, every game': '# · juegos en cancha propia, todos los juegos', '## on the seasons the rule was built on': '## en las temporadas con las que se armó la regla', 'Player props, also on paper': 'Props de jugadores, también en papel',
    '# units at the price logged · # of # graded': '# unidades al precio registrado · # de # calificados', "the book's line missed by # · lower is better": 'la línea de la casa falló por # · menos es mejor', '# or more apart': 'a # o más', 'average miss in ## · his season average # · last five #': 'error medio en ## · su promedio de temporada # · últimos cinco #',
    "November is the model's weakest month: ratings still lean on last season and it knows nothing of injuries beyond who sat the last game. That is why the paper rule starts in December.": 'Noviembre es el mes más débil del modelo: los ratings todavía se apoyan en la temporada pasada y no sabe nada de lesiones más allá de quién no jugó el último partido. Por eso la regla en papel empieza en diciembre.',
    'No past college prop lines exist to test against, so every line the books post is logged on paper and graded. The record is read once at # graded lines.': 'No existen líneas pasadas de props universitarios para probar, así que cada línea que publican las casas se registra en papel y se califica. El récord se lee una vez a las # líneas calificadas.',
    'The full method, and how far to trust it': 'El método completo y cuánto confiar en él', 'Nothing here is staked': 'Aquí no se apuesta nada', 'and none of it reaches the pro desk.': 'y nada de esto llega a la mesa profesional.', 'not': 'no', 'The paper test.': 'La prueba en papel.',
    "Home-court games, December on, the model # or more points off Hard Rock's spread, one unit on the model's side at the first line seen that day. Neutral floors and games with no Hard Rock line are never picked. A pick is logged once and never changed. The clean record starts from the ## season (##) and adds live games read at the last line seen before tip.":
      'Juegos en cancha propia, de diciembre en adelante, el modelo a # puntos o más del spread de Hard Rock, una unidad del lado del modelo en la primera línea vista ese día. Canchas neutrales y juegos sin línea de Hard Rock nunca se eligen. Un pick se registra una vez y nunca se cambia. El récord limpio empieza en la temporada ## (##) y suma juegos en vivo leídos en la última línea vista antes del salto inicial.',
    "for men's college basketball. It rates every Division I team from this season's games (offense, defense and pace, adjusted for opponent and site), starts each team from last season and its roster, takes shooting luck out, and reads who sat out a team's last game. It projects every game and is graded on every game.":
      'para el baloncesto universitario masculino. Califica a cada equipo de División I con los juegos de esta temporada (ataque, defensa y ritmo, ajustados por rival y sede), arranca a cada equipo desde la temporada pasada y su plantilla, quita la suerte en el tiro y lee quién no jugó el último partido de un equipo. Proyecta cada juego y se califica en cada juego.',
    'On ten seasons of closing lines it lands within about a tenth of a point of the line on the final margin and picks winners about as often as the favourite. It did': 'En diez temporadas de líneas de cierre queda a cerca de una décima de punto de la línea en el margen final y acierta ganadores casi tan seguido como el favorito. Eso sí,',
    'beat the closing spread by enough to bet: ## (#) on the one season held back for a clean test, where a bet at # needs #. Totals showed nothing, so totals here are projections only.': 'le ganó al spread de cierre por lo suficiente para apostar: ## (#) en la única temporada apartada para una prueba limpia, donde una apuesta a # necesita #. Los totales no mostraron nada, así que aquí los totales son solo proyecciones.',
    "The model did better against the first line of the day than against the close (##, #, over three seasons of opening lines), and the line then moved its way about four times in five. Opening lines take small bets and that test could not use Hard Rock's own number, so it is being measured live: each morning, home-court games where the model is # or more points off Hard Rock's spread are logged on paper at that line and price, then graded. It is read once at # picks.":
      'Al modelo le fue mejor contra la primera línea del día que contra el cierre (##, #, en tres temporadas de líneas de apertura), y luego la línea se movió a su favor unas cuatro veces de cada cinco. Las líneas de apertura aceptan apuestas pequeñas y esa prueba no pudo usar el número propio de Hard Rock, así que se mide en vivo: cada mañana, los juegos en cancha propia donde el modelo está a # puntos o más del spread de Hard Rock se registran en papel a esa línea y precio, y luego se califican. Se lee una vez a los # picks.',
    'Net is offense minus defense, in points per # possessions against an average team on a neutral floor. Ratings start from last season and the roster, and this season\'s games take over as they are played. Tap a team to load it into the matchup page.':
      'Neto es ataque menos defensa, en puntos por cada # posesiones contra un equipo promedio en cancha neutral. Los ratings arrancan de la temporada pasada y la plantilla, y los juegos de esta temporada toman el mando a medida que se juegan. Toca un equipo para cargarlo en la página de duelo.',
    'Any two teams, on either floor': 'Dos equipos cualquiera, en cualquiera de las dos canchas',
    "Own home edge is how many points a team's own floor is worth beyond the league's usual home edge. Market memory is how far earlier closing lines this season have sat from the model for that team, in points. The projection is the same sum the slate uses.":
      'La ventaja propia en casa es cuántos puntos vale la cancha de un equipo más allá de la ventaja de local habitual de la liga. La memoria del mercado es qué tan lejos del modelo han quedado las líneas de cierre anteriores de esta temporada para ese equipo, en puntos. La proyección es la misma suma que usa la cartelera.',
    'Points scored per # possessions against an average team': 'Puntos anotados por cada # posesiones contra un equipo promedio', 'Points allowed per # possessions against an average team': 'Puntos permitidos por cada # posesiones contra un equipo promedio', 'Where it is played': 'Dónde se juega',
    '# of # clean picks': '# de # picks limpios', '# of # graded': '# de # calificados',
  });
  Object.assign(ES2, {
    'one unit # · # a lane · paper only · tickets before Nov # at # a unit': 'una unidad # · # por carril · solo en papel · boletos antes del # de nov a # la unidad', 'one unit # · # a lane · paper only': 'una unidad # · # por carril · solo en papel',
    'Paper only': 'Solo en papel', 'Pair': 'Par', 'Settle': 'Resolver', 'Chart': 'Gráfico', 'Position': 'Posición',
    /* v4.22.1 the Board gloss, reworded so every sentence is true to the rounding on the card */
    'Average #, but a few big games lift it: he lands under # in # of outcomes.': 'Promedio #, pero unos pocos juegos grandes lo suben: queda por debajo de # en el # de los resultados.',
    'Average #, but a few short games pull it down: he lands over # in # of outcomes.': 'Promedio #, pero unos pocos juegos cortos lo bajan: queda por encima de # en el # de los resultados.',
    'Average #, but a few big games lift it: he lands under # in # of outcomes, over in # and exactly on # in #, a push.': 'Promedio #, pero unos pocos juegos grandes lo suben: queda por debajo de # en el # de los resultados, por encima en el # y justo en # en el #, un empate (push).',
    'Average #, but a few short games pull it down: he lands over # in # of outcomes, under in # and exactly on # in #, a push.': 'Promedio #, pero unos pocos juegos cortos lo bajan: queda por encima de # en el # de los resultados, por debajo en el # y justo en # en el #, un empate (push).',
    'Under # comes in # of outcomes, less often than the Over (#).': 'El Under # sale en el # de los resultados, menos seguido que el Over (#).',
    'Over # comes in # of outcomes, less often than the Under (#).': 'El Over # sale en el # de los resultados, menos seguido que el Under (#).',
    'Under # comes in # of outcomes, less often than the Over (#), with # exactly on #, a push.': 'El Under # sale en el # de los resultados, menos seguido que el Over (#), con un # justo en #, un empate (push).',
    'Over # comes in # of outcomes, less often than the Under (#), with # exactly on #, a push.': 'El Over # sale en el # de los resultados, menos seguido que el Under (#), con un # justo en #, un empate (push).',
    'It is listed because it is the only side this book quotes.': 'Aparece porque es el único lado que cotiza esta casa.',
    'It is listed because its price pays enough to make up for that: the desk gives it # and the price needs #.': 'Aparece porque su precio paga lo suficiente para compensarlo: la mesa le da # y el precio necesita #.',
    'It is listed because its price pays enough to make up for that: the desk gives it # with pushes set aside and the price needs #.': 'Aparece porque su precio paga lo suficiente para compensarlo: la mesa le da # sin contar los empates y el precio necesita #.',
    "It is listed only because its price loses less per # than the Over's.": 'Aparece solo porque su precio pierde menos por cada # que el del Over.',
    "It is listed only because its price loses less per # than the Under's.": 'Aparece solo porque su precio pierde menos por cada # que el del Under.',
    'Neither side is worth a bet at these prices.': 'Ningún lado vale una apuesta a estos precios.',
    "These are the other books' numbers, in grade order.": 'Estos son los números de las otras casas, en orden de nota.',
    'Desk chances: the model blended with what the other books imply (desk number #, model alone #).': 'Probabilidades de la mesa: el modelo combinado con lo que implican las otras casas (número de la mesa #, solo el modelo #).',
    'Desk chances: the model blended with what the other books imply (desk number #, model alone #), moved by your lineup change.': 'Probabilidades de la mesa: el modelo combinado con lo que implican las otras casas (número de la mesa #, solo el modelo #), movidas por tu cambio de alineación.',
    'Desk chances: the model blended with what the other books imply (desk number #, model alone #), at the line you set.': 'Probabilidades de la mesa: el modelo combinado con lo que implican las otras casas (número de la mesa #, solo el modelo #), en la línea que pusiste.',
    'Odds use a market-anchored projection of #: the model alone says #, # other books imply #.': 'Las probabilidades usan una proyección anclada al mercado de #: el modelo solo dice #, # casas más implican #.',
    'Odds use a market-anchored projection of #: the model alone says #, # other book imply #.': 'Las probabilidades usan una proyección anclada al mercado de #: el modelo solo dice #, # casa más implica #.',
    'Odds use a market-anchored projection of #: the model alone says #, this book implies #.': 'Las probabilidades usan una proyección anclada al mercado de #: el modelo solo dice #, esta casa implica #.',
    'The brass gate is the line: right of it is the Over.': 'La compuerta de latón es la línea: a su derecha está el Over.', 'Right of the gate, he scores.': 'A la derecha de la compuerta, anota.',
    'Any weather effect is already in the total the books post: this one opened # and is # now.': 'Cualquier efecto del clima ya está en el total que publican las casas: este abrió en # y ahora está en #.',
    "The sim is centred on the books' spread and total and does not know the weather, so the under sits near a coin flip by design.": 'El sim está centrado en el spread y el total de las casas y no sabe del clima, así que el under queda cerca de una moneda al aire por diseño.',
    'Ranks count from the most, except pace, where rank # is the fastest.': 'Los puestos cuentan desde el que más, salvo el ritmo, donde el puesto # es el más rápido.',
    'Pass rate over expected compares each call with what the league does in the same down, distance, score and clock.': 'La tasa de pase sobre lo esperado compara cada jugada con lo que hace la liga en el mismo down, distancia, marcador y reloj.',
    'A pass-heavy team against a defense that invites the pass lifts every receiving line on the card; a slow, run-first pairing shrinks the whole game.': 'Un equipo que pasa mucho contra una defensa que invita al pase sube todas las líneas de recepción de la cartelera; un duelo lento y de carrera encoge todo el juego.',
    "Each book's line and prices are turned into the number they imply, the books other than Hard Rock are averaged by their middle, and every price is checked against that.": 'La línea y los precios de cada casa se convierten en el número que implican, las casas distintas de Hard Rock se promedian por su punto medio y cada precio se compara con eso.',
    'That ratio is the job, not a slow night.': 'Esa proporción es el trabajo, no una noche floja.', 'The last # settled tickets: # paid, # lost': 'Los últimos # boletos resueltos: # pagados, # perdidos', 'The last # settled tickets: # paid, # lost, # void or push': 'Los últimos # boletos resueltos: # pagados, # perdidos, # anulados o empate',
    'Running hot: over in # of his last #': 'En racha: over en # de sus últimos #', 'Ice cold: over in only # of his last #': 'Helado: over en solo # de sus últimos #', 'Middle # of runs # to #, median #, line #': 'El # central de las corridas de # a #, mediana #, línea #',
    'of # opening drives ended in a touchdown, rank': 'de # series iniciales terminaron en touchdown, puesto',
  });
  const KW = { Value: 'Valor', Watch: 'Seguir', 'On hold': 'En espera', Pass: 'Pasar' }, md2 = (m, d) => `${d} de ${MON[m] || m}`, cnt2 = (n, one, many) => `${n} ${n === '1' ? one : many}`, pas = n => n === 'none' ? 'ninguno pasó' : n === '1' ? '1 pasó' : `${n} pasaron`;
  const TICK = [[/\bBOOKS\b/g, 'CASAS'], [/\bMODEL\b/g, 'MODELO'], [/\bEDGE\b/g, 'VENTAJA'], [/\bTO WIN\b/g, 'DE GANAR'], [/TRACKED, NO STAKE/g, 'SEGUIDO, SIN APUESTA']];
  const RX2 = [
    /* the Desk's one sentence for the day. v4.22.1: one sentence per lane, and every count agrees with its noun */
    [/^Of ([\d,]+) (NBA|NFL) prop sides? priced for (\w+) (\d+), (none|\d+) passed every test at midday and the desk logged (\d+) edge plays?( counting the evening pass)?\.$/, m => `De ${cnt2(m[1], 'lado', 'lados')} de props de ${m[2]} con precio para el ${md2(m[3], m[4])}, ${pas(m[5])} todas las pruebas al mediodía y la mesa registró ${cnt2(m[6], 'jugada con ventaja', 'jugadas con ventaja')}${m[7] ? ' contando la corrida de la tarde' : ''}.`],
    [/^Of ([\d,]+) (NBA|NFL) prop sides? priced for (\w+) (\d+), (none|\d+) passed every test but none was logged as an edge play\.$/, m => `De ${cnt2(m[1], 'lado', 'lados')} de props de ${m[2]} con precio para el ${md2(m[3], m[4])}, ${pas(m[5])} todas las pruebas, pero ninguno se registró como jugada con ventaja.`],
    [/^Of ([\d,]+) (NBA|NFL) prop sides? priced for (\w+) (\d+), none passed every test for an edge play\.$/, m => `De ${cnt2(m[1], 'lado', 'lados')} de props de ${m[2]} con precio para el ${md2(m[3], m[4])}, ninguno pasó todas las pruebas para una jugada con ventaja.`],
    [/^Of ([\d,]+) (NBA|NFL) prop sides? priced for (\w+) (\d+), none passed every test, so the desk made no bet\.$/, m => `De ${cnt2(m[1], 'lado', 'lados')} de props de ${m[2]} con precio para el ${md2(m[3], m[4])}, ninguno pasó todas las pruebas, así que la mesa no apostó.`],
    [/^No midday count is on file for (NBA|NFL) on (\w+) (\d+); the desk logged (\d+) edge plays?( counting the evening pass)?\.$/, m => `No hay conteo del mediodía para la ${m[1]} el ${md2(m[2], m[3])}; la mesa registró ${cnt2(m[4], 'jugada con ventaja', 'jugadas con ventaja')}${m[5] ? ' contando la corrida de la tarde' : ''}.`],
    [/^No midday count is on file for (NBA|NFL) on (\w+) (\d+)\.$/, m => `No hay conteo del mediodía para la ${m[1]} el ${md2(m[2], m[3])}.`],
    [/^No (NBA|NFL) prop sides were priced for (\w+) (\d+), so the desk made no bet\.$/, m => `No se les puso precio a lados de props de ${m[1]} para el ${md2(m[2], m[3])}, así que la mesa no apostó.`],
    [/^The confident lane, which runs on its own, logged (\d+) confident plays?\.$/, m => `El carril de confianza, que corre por su cuenta, registró ${cnt2(m[1], 'jugada de confianza', 'jugadas de confianza')}.`],
    [/^(\d+) leans? (?:was|were) added as the fallback for a day short of bets\.$/, m => m[1] === '1' ? 'Se añadió 1 lean como respaldo para un día con pocas apuestas.' : `Se añadieron ${m[1]} leans como respaldo para un día con pocas apuestas.`],
    [/^The desk made no bet\.$/, () => 'La mesa no apostó.'],
    [/^(NBA|NFL) props are on hold while the model is rechecked: ([\d,]+) sides? (?:was|were) priced for (\w+) (\d+) and none was bet\.$/, m => `Los props de ${m[1]} están en pausa mientras se revisa el modelo: se le puso precio a ${cnt2(m[2], 'lado', 'lados')} para el ${md2(m[3], m[4])} y no se apostó ninguno.`],
    [/^(NBA|NFL) props are on hold while the model is rechecked\.$/, m => `Los props de ${m[1]} están en pausa mientras se revisa el modelo.`],
    [/^(\w+) (\d+) in numbers: ([\d,]+) sides? priced, (\d+) passed every edge test, (\d+) logged at midday(?:, (\d+) held back because the edge was too large to trust)?\.(?: Confident lane: ([\d,]+) prices? checked(?: \(([\d,]+) of them on alternate lines, not the main line\))?, (?:(\d+) passed its tests, )?(\d+) logged\.)?$/, m =>
      `El ${md2(m[1], m[2])} en números: ${cnt2(m[3], 'lado', 'lados')} con precio, ${m[4]} ${m[4] === '1' ? 'pasó' : 'pasaron'} todas las pruebas de ventaja, ${m[5]} ${m[5] === '1' ? 'registrado' : 'registrados'} al mediodía${m[6] ? `, ${m[6]} ${m[6] === '1' ? 'retenido' : 'retenidos'} porque la ventaja era demasiado grande para confiar` : ''}.${m[7] ? ` Carril de confianza: ${cnt2(m[7], 'precio revisado', 'precios revisados')}${m[8] ? ` (${m[8]} de ellos en líneas alternas, no en la principal)` : ''}, ${m[9] != null ? `${m[9]} ${m[9] === '1' ? 'pasó' : 'pasaron'} sus pruebas, ` : ''}${m[10]} ${m[10] === '1' ? 'registrado' : 'registrados'}.` : ''}`],
    [/^(?:NBA|NFL) at \S+ [AP]M: .*$/, m => { const o = []; for (const x of m[0].split(' · ')) { const q = /^(NBA|NFL) at (\S+ [AP]M): (\d+) of (\d+) props moved, (\d+) sides cleared every test, (\d+) new tickets?$/.exec(x); if (!q) return null;
      o.push(`${q[1]} a las ${q[2]}: ${q[3]} de ${q[4]} props se movieron, ${q[5]} lados pasaron todas las pruebas, ${cnt2(q[6], 'boleto nuevo', 'boletos nuevos')}`); } return o.join(' · '); }],
    [/^the closest calls from (\w+) (\d+) and the test each one failed$/, m => `los casos más reñidos del ${md2(m[1], m[2])} y la prueba que falló cada uno`],
    [/^Evening pass ran (\S+ [AP]M)(?:, late prices (\S+ [AP]M))?(?: · (\d+) scratched)?$/, m => `La corrida de la tarde salió a las ${m[1]}${m[2] ? `, precios tardíos ${m[2]}` : ''}${m[3] ? ` · ${cnt2(m[3], 'retirado', 'retirados')}` : ''}`],
    [new RegExp('^(Last night|Yesterday|Tonight|Today) · (' + MK + ') (\\d+)$'), m => `${{ 'Last night': 'Anoche', Yesterday: 'Ayer', Tonight: 'Esta noche', Today: 'Hoy' }[m[1]]} · ${md2(m[2], m[3])}`],
    /* Board rank words */
    [/^Pick (\d+)(: ?| · )(.*)$/, m => `Pick ${m[1]}${m[2]}${m[3]}`],
    [/^Top graded (\d+) · (Value|Watch|On hold|Pass)(: ?| · )?(.*)$/, m => `Mejor calificado ${m[1]} · ${KW[m[2]]}${m[3] || ''}${m[4]}`],
    [/^No\. (\d+) by projection(: ?| · )?(.*)$/, m => `N.º ${m[1]} por proyección${m[2] || ''}${m[3]}`],
    [/^The desk is not betting (NBA|NFL) props while its model is rechecked\.$/, m => `La mesa no está apostando props de ${m[1]} mientras se revisa su modelo.`],
    [/^Model projection ([\d.%]+) (.+?) · No book line yet · fair line (\S+) (.+)$/, m => `Proyección del modelo ${m[1]} ${m[2]} · Aún sin línea de casa · línea justa ${m[3]} ${m[4]}`],
    [/^Model projection ([\d.%]+) (.+?) · (Over|Under|Yes|No) ?([\d.]*) ?(.+?) at ([+\-−]?\d+) · rated (\w+)$/, m => `Proyección del modelo ${m[1]} ${m[2]} · ${m[3] === 'Yes' ? 'Sí' : m[3]}${m[4] ? ' ' + m[4] : ''} ${m[5]} a ${m[6]} · ${m[7] === 'HOLD' ? 'en espera' : 'nota ' + m[7]}`],
    [/^Desk projection ([\d.]+) (.+?) \(model ([\d.]+)\) · (Over|Under) ([\d.]+) (.+?) at ([+\-−]?\d+) · rated HOLD$/, m => `Proyección de la mesa ${m[1]} ${m[2]} (modelo ${m[3]}) · ${m[4]} ${m[5]} ${m[6]} a ${m[7]} · en espera`],
    [/^at ([A-Z][\w .']*)$/, m => `en ${m[1]}`],
    /* the memo */
    [/^(\d+) sportsbooks?(?: and (\d+) exchanges?)? · best value at (.+)$/, m => `${cnt2(m[1], 'casa de apuestas', 'casas de apuestas')}${m[2] ? ` y ${cnt2(m[2], 'mercado de intercambio', 'mercados de intercambio')}` : ''} · mejor valor en ${m[3]}`],
    [/^Stress test (\w+): sit a teammate and reprice$/, m => `Prueba de estrés ${m[1]}: sienta a un compañero y recalcula`],
    [/^His last (\d+) games, oldest first: ([\d., ]+)\. The line is ([\d.]+)\.$/, m => `Sus últimos ${m[1]} juegos, del más antiguo al más reciente: ${m[2]}. La línea es ${m[3]}.`],
    /* sim, games */
    [/^([A-Z]{2,4}) by ([\d.]+\+?)$/, m => `${m[1]} por ${m[2]}`], [/^([A-Z]{2,4}) by ([\d.]+) to ([A-Z]{2,4}) by ([\d.]+)$/, m => `${m[1]} por ${m[2]} a ${m[3]} por ${m[4]}`],
    [/^([A-Z]{2,4}) ([\d.]+) to ([\d.]+) · ([A-Z]{2,4}) ([\d.]+) to ([\d.]+)$/, m => `${m[1]} ${m[2]} a ${m[3]} · ${m[4]} ${m[5]} a ${m[6]}`],
    [/^Model had ([A-Z]{2,4}) by ([\d.]+)$/, m => `El modelo tenía a ${m[1]} por ${m[2]}`], [/^([A-Z]{2,4}) at ([A-Z]{2,4})$/, m => `${m[1]} en ${m[2]}`],
    [/^([\d.]+) toward ([A-Z]{2,4}) · (away from|toward) our side$/, m => `${m[1]} hacia ${m[2]} · ${m[3] === 'toward' ? 'hacia' : 'lejos de'} nuestro lado`],
    [/^(?:BOOKS|MODEL) [A-Z].*$/, m => { let s = m[0]; for (const [re, es] of TICK) s = s.replace(re, es); return s; }],
    [/^as of (.+)$/, m => `al ${dEs(m[1])}`], [/^Sims as of (.+)\.$/, m => `Sims al ${dEs(m[1])}.`],
    [/^(\d+) games this week sit in the (.+?) group: (.+)\. The dashed mark is ([\d.%]+), break-even at ([+\-−]?\d+)\.$/, m => `${m[1]} juegos de esta semana están en el grupo de ${m[2].replace('wind', 'viento')}: ${m[3].replace(/ at /g, ' en ')}. La marca punteada es ${m[4]}, el punto de equilibrio a ${m[5]}.`],
    [/^One simulated run of ([A-Z]{2,4}) at ([A-Z]{2,4}), played out$/, m => `Una corrida simulada de ${m[1]} en ${m[2]}, jugada completa`],
    [/^Histogram of final margins\. ([A-Z]{2,4}) wins ([\d.%]+) of runs\.$/, m => `Histograma de márgenes finales. ${m[1]} gana ${m[2]} de las corridas.`],
    [/^Chance of (over [\d.]+|scores): sim ([\d.%]+)(?:, desk ([\d.%]+))?(?:, books ([\d.%]+))?$/, m => `Probabilidad de ${m[1].replace('scores', 'anotar')}: sim ${m[2]}${m[3] ? ', mesa ' + m[3] : ''}${m[4] ? ', casas ' + m[4] : ''}`],
    /* research */
    [/^(RB|WR|TE|QB|FB)(\d*) · (\w+) · (\d+) runs · ([\d.%]+) of team carries$/, m => `${m[1]}${m[2]} · ${m[3]} · ${m[4]} carreras · ${m[5]} de los acarreos del equipo`],
    [/^receiving against the (.+) defense$/, m => `recibiendo contra la defensa de los ${m[1]}`], [/^The (.+) have allowed one on ([\d.%]+) of (\d+), rank$/, m => `Los ${m[1]} han permitido uno en ${m[2]} de ${m[3]}, puesto`],
    [/^(\w+) inside the (\d+)$/, m => `${m[1]} dentro de la ${m[2]}`], [/^of ([\d.]+) trips a game end in a touchdown\. The (.+) allow one on ([\d.%]+) of ([\d.]+) trips a game, rank$/, m => `de ${m[1]} viajes por juego terminan en touchdown. Los ${m[2]} permiten uno en ${m[3]} de ${m[4]} viajes por juego, puesto`],
    [/^(\w+) line against the (.+) front$/, m => `Línea de ${m[1]} contra el frente de los ${m[2]}`], [/^(\w+) in coverage: what each defender has allowed$/, m => `${m[1]} en cobertura: lo que ha permitido cada defensor`],
    [/^The open circle is (\w+), the diamond is (\w+), the dashed tick is the league's middle team\.$/, m => `El círculo abierto es ${m[1]}, el rombo es ${m[2]}, la marca punteada es el equipo medio de la liga.`],
    [/^The line is Hard Rock's where it has one, otherwise the middle line across the other books in the (.+) pull, plus any you entered on the Board\.$/, m => `La línea es la de Hard Rock donde tiene una; si no, la línea media entre las otras casas en la consulta de ${m[1]}, más las que ingresaste en el Tablero.`],
    [/^From the (.+) pull\.$/, m => `De la consulta de ${m[1]}.`],
    [/^On (.+) the desk priced ([\d,]+) (NBA|NFL) sides and bet (\d+)\.$/, m => `El ${m[1]} la mesa puso precio a ${m[2]} lados de ${m[3]} y apostó ${m[4]}.`],
    [/^(Next|Previous) sheet: (.+)$/, m => `Hoja ${m[1] === 'Next' ? 'siguiente' : 'anterior'}: ${(tr(m[2]) || m[2]).trim()}`], [/^(NBA|NFL) trends by split$/, m => `Tendencias por situación de ${m[1]}`],
    [/^(\w+) allows (\w+?)s ([\d.%+\-−]+) yards against the league$/, m => `${m[1]} permite a los ${m[2]} ${m[3]} yardas frente a la liga`],
    /* college record rows and the header's spoken line */
    [/^(.+) at (.+) · (\S+) · (missed|covered) by ([\d.]+)(?: · closed (.+) ([+\-−]?[\d.]+))?$/, m => `${m[1]} en ${m[2]} · ${m[3]} · ${m[4] === 'missed' ? 'falló' : 'cubrió'} por ${m[5]}${m[6] ? ` · cerró ${m[6]} ${m[7]}` : ''}`],
    [/^(College|NBA|NFL) slate (.+?), stats through (.+?), updated (.+?)(, stale)?$/, m => `Cartelera ${m[1] === 'College' ? 'universitaria' : m[1]} ${dEs(m[2]).replace(' to ', ' a ')}, datos hasta ${dEs(m[3])}, actualizado ${dEs(m[4])}${m[5] ? ', atrasado' : ''}`],
    /* ticket heads with names */
    [new RegExp("^A confident play: the books rate (over|under) ([\\d.]+) (.+?) an? ([\\d.]+%) shot, the model agrees, and (.+?) charges no more than that\\.$"), m => `Una jugada de confianza: las casas le dan al ${m[1] === 'over' ? 'Over' : 'Under'} ${m[2]} ${un(m[3])} una probabilidad de ${m[4]}, el modelo coincide y ${m[5]} no cobra más que eso.`],
    [/^Takes the slot of (.+?), scratched(?: at (.+?))?\.$/, m => `Toma el lugar de ${m[1]}, retirado${m[2] ? ' a las ' + m[2] : ''}.`],
    [/^Scratched at (.+?): (.+?) is (.+)\.$/, m => `Retirado a las ${m[1]}: ${m[2]} está ${{ out: 'fuera', doubtful: 'en duda', questionable: 'dudoso', inactive: 'inactivo' }[m[3]] || m[3]}.`],
    [new RegExp("^(?!.*\\. [A-Z])Each ball is one game from the desk's curve for (.+), ([^.,]+)\\.$"), m => `Cada bola es un juego de la curva de la mesa para ${m[1]}, ${stat(m[2]) || un(m[2])}.`],
  ];
  for (const k in ES2) ES[k] = ES2[k];
  RX.unshift(...RX2);
  /* weather words (weather.py writes them) and the lines built from them */
  const WXW = { 'thunderstorms': 'tormentas eléctricas', 'heavy snow': 'nieve fuerte', 'snow': 'nieve', 'heavy rain': 'lluvia fuerte', 'rain': 'lluvia', 'showers possible': 'posibles chubascos', 'very windy': 'muy ventoso', 'windy': 'ventoso',
    'breezy': 'con brisa', 'frigid': 'gélido', 'freezing': 'helado', 'hot': 'caluroso', 'dry': 'seco', 'light wind': 'viento suave', 'clear': 'despejado', 'cloudy': 'nublado', 'overcast': 'cubierto', 'fog': 'niebla', 'drizzle': 'llovizna', 'partly cloudy': 'parcialmente nublado', 'mostly clear': 'mayormente despejado' };
  const wxEs = s => { const o = []; for (const p0 of s.split(', ')) { const p = p0.trim(), k = WXW[p.toLowerCase()]; let v = null;
      if (k) v = p.charAt(0) === p.charAt(0).toUpperCase() ? k.charAt(0).toUpperCase() + k.slice(1) : k;
      else if (/^[\d.]+ mph$/.test(p) || /^-?[\d.]+°$/.test(p)) v = p; else if (/^gusts [\d.]+$/.test(p)) v = 'ráfagas ' + p.slice(6); else if (/^[\d.]+% rain$/.test(p)) v = p.replace('rain', 'de lluvia');
      if (v == null) return null; o.push(v); } return o.join(', '); };
  for (const k in WXW) { const K = k.charAt(0).toUpperCase() + k.slice(1); if (ES[K] == null && k !== 'clear') ES[K] = WXW[k].charAt(0).toUpperCase() + WXW[k].slice(1); }
  Object.assign(ES, {
    '# of # outdoor game has weather worth a look:': '# de # juego al aire libre tiene un clima que vale la pena mirar:', '# of # outdoor games has weather worth a look:': '# de # juegos al aire libre tiene un clima que vale la pena mirar:',
    '# of # outdoor game have weather worth a look:': '# de # juego al aire libre tienen un clima que vale la pena mirar:',
    'No outdoor game has rain at # or wind at # mph. # to keep an eye on:': 'Ningún juego al aire libre tiene lluvia al # ni viento de # mph. # para vigilar:', 'A calm week. None of the # outdoor games has wind at # mph or a # chance of rain.': 'Una semana tranquila. Ninguno de los # juegos al aire libre tiene viento de # mph ni # de probabilidad de lluvia.',
    'No forecast is on file for the outdoor games yet. It comes with the next daily run.': 'Aún no hay pronóstico en archivo para los juegos al aire libre. Llega con la próxima corrida diaria.', 'Every game left this week is indoors.': 'Todos los juegos que quedan esta semana son bajo techo.',
    'Covered, open sides': 'Cubierto, lados abiertos', 'Neutral site': 'Sede neutral', 'Roof not on file': 'Techo sin dato',
  });
  RX.unshift(
    [/^\((.+?)\)(;|, and (\d+) more\.|\.)?$/, m => { const w = wxEs(m[1]); return w == null ? null : `(${w})${m[3] ? `, y ${m[3]} más.` : m[2] || ''}`; }],
    [/^([A-Z]{2,4}) at ([A-Z]{2,4}) · (.+)$/, m => { const w = wxEs(m[3]); return w == null ? null : `${m[1]} en ${m[2]} · ${w}`; }],
    [/^(.+) · ([\d,]+) · was ([+\-−]?[\d.]+%?)$/, m => `${(tr(m[1]) || m[1]).trim().replace(/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b/g, x => MON[x]).replace(' to ', ' a ')} · ${m[2]} · antes ${m[3]}`]
  );
  Object.assign(ES, {
    /* short labels: tickets, the memo, the Board */
    'Confident play': 'Jugada de confianza', 'Evening': 'Tarde', 'Late swap': 'Cambio tardío', 'Line, midday → evening': 'Línea, mediodía → tarde', 'desk over # → #': 'over de la mesa # → #', 'Desk over': 'Over de la mesa',
    'Close': 'Cerrar', 'Line': 'Línea', 'Projection': 'Proyección', 'Push': 'Empate', 'Stake $': 'Monto $', 'Suggested stake': 'Monto sugerido', 'Fair odds': 'Precio justo', 'EV per #': 'Valor esperado por #', 'Desk Over': 'Over de la mesa', 'Desk Under': 'Under de la mesa',
    'Desk Yes': 'Sí de la mesa', 'Desk No': 'No de la mesa', 'Clear line': 'Borrar la línea', 'Book terms': 'Condiciones de la casa', 'Projected minutes': 'Minutos proyectados', 'Points per # min': 'Puntos por # min', 'Assists per # min': 'Asistencias por # min',
    'Rebounds per # min': 'Rebotes por # min', 'Shots per # min': 'Tiros por # min', 'Threes per # min': 'Triples por # min', 'Last # games': 'Últimos # juegos', 'best value': 'mejor valor', '(old build #)': '(versión anterior #)',
    'Catch rate': 'Tasa de recepción', 'Fair': 'Justo', 'Fair price': 'Precio justo', 'Model proj.': 'Proy. modelo', 'Desk proj.': 'Proy. mesa', 'Opponent pass defense': 'Defensa de pase del rival', 'Opponent run defense': 'Defensa de carrera del rival', 'Scores': 'Anota',
    'TD rate per carry': 'Tasa de TD por acarreo', 'TD rate per target': 'Tasa de TD por objetivo', 'Team pass attempts': 'Intentos de pase del equipo', 'Team rush attempts': 'Acarreos del equipo', 'Team scoring outlook': 'Panorama de anotación del equipo',
    'Yards per catch': 'Yardas por recepción', 'Yards per carry': 'Yardas por acarreo', 'Yes': 'Sí', 'Yes odds': 'Precio del Sí', 'final': 'final', 'No score': 'No anota',
    /* parlay, sim, stress */
    '# more fit': 'caben # más', 'ADD LEGS BELOW': 'AGREGA SELECCIONES ABAJO', 'RUN': 'CORRIDA', 'Clear scenario': 'Borrar el escenario', 'history says less': 'el historial dice menos', 'history says more': 'el historial dice más',
    /* games and game record */
    'Final': 'Final', 'New': 'Nuevo', 'No games match.': 'Ningún juego coincide.', '# game': '# juego', '# games': '# juegos', 'Edge spots since #': 'Situaciones con ventaja desde #', 'Spread picks since #': 'Picks de spread desde #', 'Median total': 'Total mediano', 'Outdoor games': 'Juegos al aire libre',
    'Unders outdoors, wind #+ mph': 'Unders al aire libre, viento de #+ mph', 'Unders outdoors, wind under #': 'Unders al aire libre, viento menor de #', 'Week # · kickoff forecast': 'Semana # · pronóstico al kickoff', 'Wind': 'Viento', 'Wind #+ mph': 'Viento #+ mph',
    'Model # · final #': 'Modelo # · final #', '## · about break-even': '## · cerca del punto de equilibrio', '## · line then moved our way': '## · luego la línea se movió a nuestro favor', '## · no edge': '## · sin ventaja',
    'Line moves · # games since ##': 'Movimientos de línea · # juegos desde ##', 'Line moves · # games since #': 'Movimientos de línea · # juegos desde #', 'late injury news keeps moving NBA lines': 'las noticias tardías de lesiones siguen moviendo las líneas de la NBA',
    '## · open-source model': '## · modelo de código abierto', '## · see note': '## · ver nota', 'volume × share × efficiency': 'volumen × participación × eficiencia',
    /* research, NBA */
    '# day rest': '# día de descanso', '# days rest': '# días de descanso', '#+ days rest': '#+ días de descanso', 'Average': 'Promedio', 'Best over': 'Mejor over', 'Best under': 'Mejor under', 'Books a prop': 'Casas por prop', 'Books imply': 'Las casas implican',
    'Desk agrees': 'La mesa coincide', 'Fewer shots': 'Menos tiros', 'More shots': 'Más tiros', 'Ice cold': 'Helado', 'Running hot': 'En racha', 'Last #': 'Últimos #', 'Market grades': 'Notas de mercado', 'Middle line': 'Línea media', 'Off market': 'Fuera de mercado',
    'Reading a grade.': 'Cómo leer una nota.', 'Shooting cold': 'Puntería fría', 'Shooting hot': 'Puntería caliente', 'Shots a game': 'Tiros por juego', 'Show as': 'Mostrar como', "Tonight's spots": 'Situaciones de esta noche', 'Worst': 'Peor',
    'average quotes per prop': 'cotizaciones promedio por prop', 'no games': 'sin juegos', 'tonight': 'esta noche', 'vs middle defense': 'contra defensa media', 'vs soft defense': 'contra defensa blanda', 'vs tough defense': 'contra defensa dura',
    'vs middle defense · ##': 'contra defensa media · ##', 'vs soft defense · ##': 'contra defensa blanda · ##', 'vs tough defense · ##': 'contra defensa dura · ##',
    /* research, NFL */
    '# runs': '# carreras', '#nd half': '#.ª mitad', '#st half': '#.ª mitad', 'Air yards share': 'Parte de yardas aéreas', 'Carry share': 'Parte de acarreos', 'Defense': 'Defensa', 'Offense': 'Ataque', 'Defense: blitz rate': 'Defensa: tasa de blitz', 'EPA a play': 'EPA por jugada',
    'First TDs': 'Primeros TD', 'First touchdown': 'Primer touchdown', 'Full game': 'Juego completo', 'League: #.': 'Liga: #.', 'Looks a game': 'Oportunidades por juego', 'Model fair price': 'Precio justo del modelo', 'Pass rate over expected': 'Tasa de pase sobre lo esperado',
    'Plays a game': 'Jugadas por juego', 'Pressure rate': 'Tasa de presión', 'QB hits a game': 'Golpes al QB por juego', 'Rec yards': 'Yardas por recepción', 'Red zone looks a game': 'Oportunidades en zona roja por juego', 'Red zone share': 'Parte en zona roja',
    'Run lanes': 'Carriles de carrera', 'Run-pass option': 'Opción de carrera o pase', 'Rush yards': 'Yardas por tierra', 'Sack rate': 'Tasa de capturas', 'Target share': 'Parte de objetivos', 'Team board': 'Tablero de equipos', 'Team share': 'Parte del equipo',
    'Yards a carry': 'Yardas por acarreo', 'Yards a play': 'Yardas por jugada', 'Yards a target': 'Yardas por objetivo',
    /* college */
    '# units · needs #': '# unidades · necesita #', 'College basketball': 'Baloncesto universitario', 'Model #': 'Modelo #', 'PROJ. FINAL': 'FINAL PROY.', 'Paper record': 'Récord en papel', 'Season board': 'Tablero de la temporada', 'Tracked · no stake': 'Seguido · sin apuesta',
    'Today · # games · # paper picks · tracked, no stake': 'Hoy · # juegos · # picks en papel · seguido, sin apuesta', 'Today · # games · # paper pick · tracked, no stake': 'Hoy · # juegos · # pick en papel · seguido, sin apuesta',
    'Compare any two teams': 'Compara dos equipos cualquiera', 'FAIR': 'JUSTO', 'All games': 'Todos los juegos', 'College props': 'Props universitarios', 'Minutes': 'Minutos', 'More': 'Más', 'Show all # players': 'Mostrar los # jugadores',
    'Show all # teams': 'Mostrar los # equipos', 'no line': 'sin línea', 'season # · last five #': 'temporada # · últimos cinco #', '# units': '# unidades', '# · # units': '# · # unidades', 'Average miss': 'Error medio', 'Model side': 'Lado del modelo',
    'Tested, points': 'Probado, puntos', 'Tested, ten seasons': 'Probado, diez temporadas', 'tracked picker': 'modelo en seguimiento', 'sat last game: none': 'no jugó el último: ninguno',
  });
  const spotEs = (m, rest) => `Las situaciones de esta noche son en las que está hoy: local o visitante, ${rest} y cuánto permite el rival en esta estadística (#${m} es el que más permite). El número es qué tan seguido superó la línea de esta noche en juegos pasados en esas mismas situaciones, junto a su récord en todos ellos.`;
  RX.unshift(
    [/^Tonight's spots are the situations he is in tonight: home or away, (days of rest|the length of the week), and how much the opponent gives up in this stat \(#(\d+) gives up the most\)\. The number is how often he went over tonight's line in past games in those same spots, next to his record over all of them\.$/, m => spotEs(m[2], m[1] === 'days of rest' ? 'días de descanso' : 'lo larga que fue la semana')],
    [new RegExp('^As a projection · (' + SK + ')$', 'i'), m => `Como proyección · ${stat(m[1])}`],
    [/^(Over|Under|Yes|No) ([\d.]+) (.+?) ([+\-−]\d+) · edge ([+\-−][\d.]+)$/, m => `${m[1] === 'Yes' ? 'Sí' : m[1]} ${m[2]} ${m[3]} ${m[4]} · ventaja ${m[5]}`],
    [/^([A-Z]{2,4}) @ ([A-Z]{2,4}) · books ([+\-−]?[\d.]+)$/, m => `${m[1]} @ ${m[2]} · casas ${m[3]}`],
    [/^value missing (.+) \(Game Score\) · ESPN (.+)$/, m => `valor ausente ${m[1]} (Game Score) · ESPN ${dEs(m[2])}`],
    [/^Our ratings ([A-Z]{2,4} [+\-−]?[\d.]+) · (.+) vs (.+) · unders went ([\d-]+) outdoors in (\d+)\+ mph wind$/, m => `Nuestros ratings ${m[1]} · ${m[2]} contra ${m[3]} · los unders fueron ${m[4]} al aire libre con viento de ${m[5]}+ mph`],
    [/^([A-Z]{2,4}) wins ([\d.%]+)$/, m => `${m[1]} gana ${m[2]}`], [/^([A-Z]{2,4}) · fair ([+\-−]?\d+)$/, m => `${m[1]} · justo ${m[2]}`], [/^line ([A-Z]{2,4}) ([+\-−]?[\d.]+)$/, m => `línea ${m[1]} ${m[2]}`],
    [/^Final margin, ([A-Z]{2,4}) minus ([A-Z]{2,4}), all ([\d,]+) runs$/, m => `Margen final, ${m[1]} menos ${m[2]}, las ${m[3]} corridas`],
    [/^([A-Z]{2,4}) (defense|offense|first two drives)$/, m => `${{ defense: 'Defensa de', offense: 'Ataque de', 'first two drives': 'Dos primeras series de' }[m[2]]} ${m[1]}`], [/^([A-Z]{2,4}) allows ([\d.]+)$/, m => `${m[1]} permite ${m[2]}`],
    [/^(\w+) · full game$/, m => `${m[1]} · juego completo`], [/^([A-Z]{2,5}) home$/, m => `${m[1]} en casa`],
    [/^Today (\d[\d:]* [AP]M ET)$/, m => `Hoy ${m[1]}`], [/^Today · (\d[\d:]* [AP]M ET)( · Neutral site)?$/, m => `Hoy · ${m[1]}${m[2] ? ' · Sede neutral' : ''}`],
    [/^([A-Z0-9][A-Z0-9&'.\-]{1,6}) (at|vs) ([A-Z0-9][A-Z0-9&'.\-]{1,6})(?: · (Today|Tomorrow|Yesterday|[A-Z][a-z]{2}, [A-Z][a-z]{2} \d{1,2}))?(?: · (\d{1,2}:\d{2} [AP]M ET))?( · Neutral site)?$/, m => `${m[1]} ${m[2] === 'at' ? 'en' : 'vs'} ${m[3]}${m[4] ? ' · ' + ({ Today: 'Hoy', Tomorrow: 'Mañana', Yesterday: 'Ayer' }[m[4]] || m[4]) : ''}${m[5] ? ' · ' + m[5] : ''}${m[6] ? ' · Cancha neutral' : ''}`],      // v4.30.1: the game line on a college card ("BYU at SDSU · 10:00 PM ET")
    [/^(\w+) · ([A-Z]{1,2}) · (\d+) min projected(?: · (\d+) games? so far)?( · sat last game)?$/, m => `${m[1]} · ${m[2]} · ${m[3]} min proyectados${m[4] ? ` · ${m[4]} ${m[4] === '1' ? 'juego' : 'juegos'} hasta ahora` : ''}${m[5] ? ' · no jugó el último' : ''}`],
    [/^(\d+) teams · ratings through (.+)$/, m => `${m[1]} equipos · ratings hasta ${dEs(m[2])}`], [/^games through (.+)$/, m => `juegos hasta ${dEs(m[1])}`],
    [new RegExp('^(' + SK + '|Points|Rebounds|Assists) (over [\\d.]+ )?· (.+)$', 'i'), m => { const st = Stat(m[1]) || STAT[m[1].toLowerCase()]; return st ? `${st} ${m[2] ? m[2].replace('over', 'over') : ''}· ${m[3]}` : null; }]
  );
  /* v4.22.0 dates. The page now writes every date in English whatever the phone's language, and this layer turns it to Spanish
     (4.21.0 could print "La cartelera del Dec 3" on an English phone, or a Spanish date inside an English page). */
  const DAYL = { Sunday: 'domingo', Monday: 'lunes', Tuesday: 'martes', Wednesday: 'miércoles', Thursday: 'jueves', Friday: 'viernes', Saturday: 'sábado' }, DLK = Object.keys(DAYL).join('|');
  const dEs = s => s.replace(new RegExp('\\b(' + DLK + ')\\b', 'g'), x => DAYL[x]).replace(new RegExp('\\b(' + DK + ')\\b(?=,| \\d| ' + '(?:' + MK + ')' + ')', 'g'), x => DAY[x]).replace(new RegExp('\\b(' + MK + ') (\\d{1,2})\\b', 'g'), (_, m, d) => `${d} de ${MON[m]}`).replace(/\bToday\b/g, 'Hoy').replace(/\bTomorrow\b/g, 'Mañana').replace(/\bYesterday\b/g, 'Ayer').replace(/\bTonight\b/g, 'Esta noche');
  RX.unshift(
    [new RegExp('^The card from (' + MK + ') (\\d+)$'), m => `La cartelera del ${m[2]} de ${MON[m[1]]}`],
    [new RegExp('^(' + DLK + ')(?:, (' + MK + ') (\\d+))?$'), m => DAYL[m[1]] + (m[2] ? `, ${m[3]} de ${MON[m[2]]}` : '')],
    [new RegExp('^(' + DLK + ') (night|afternoon|morning)$'), m => `${DAYL[m[1]]} por la ${{ night: 'noche', afternoon: 'tarde', morning: 'mañana' }[m[2]]}`], [new RegExp('^(' + DLK + ') ([\\d:]+ [AP]M)$'), m => `${DAYL[m[1]]} ${m[2]}`],
    [new RegExp('^(?:Today|Tomorrow|Yesterday|(?:' + DK + '), (?:' + MK + ') \\d+)(?:, (?:Today|Tomorrow|Yesterday|(?:' + DK + '), (?:' + MK + ') \\d+))* · (\\d+) games?$'), m => dEs(m[0].replace(/ · \d+ games?$/, '')) + ` · ${m[1]} ${m[1] === '1' ? 'juego' : 'juegos'}`],
    [new RegExp('^(' + DK + '), (' + MK + ') (\\d+) · ([\\d:]+ [AP]M) · (Outdoors|Dome|Retractable roof|Covered, open sides|Neutral site|Roof not on file)$'), m => `${DAY[m[1]]}, ${m[3]} de ${MON[m[2]]} · ${m[4]} · ${ROOF[m[5]] || ES[m[5]] || m[5]}`],
    [new RegExp('^(' + DK + ') ([\\d:]+ [AP]M)$'), m => `${DAY[m[1]]} ${m[2]}`], [new RegExp('^(Tonight|Today|Tomorrow) ([\\d:]+ [AP]M)$'), m => `${dEs(m[1])} ${m[2]}`],
    [new RegExp('^runs of (' + DK + '), (' + MK + ') (\\d+)(.*)$'), m => `corridas del ${DAY[m[1]]}, ${m[3]} de ${MON[m[2]]}${m[4]}`]
  );
  Object.assign(ES, { 'Show all # games': 'Mostrar los # juegos', 'Rest of the roster (# player)': 'Resto de la plantilla (# jugador)', 'Retractable roof': 'Techo retráctil', 'Dome': 'Domo', 'Points ▾': 'Puntos ▾', 'Points ▴': 'Puntos ▴' });
  RX.unshift([/^Our ratings (.+?) · (.+) vs (.+) · unders went ([\d-]+) outdoors in (\d+)\+ mph wind$/, m => `Nuestros ratings ${m[1]} · ${m[2]} contra ${m[3]} · los unders fueron ${m[4]} al aire libre con viento de ${m[5]}+ mph`]);
  /* v4.35.0 the NFL spread picks board */
  RX.unshift([new RegExp('^Logged since (' + MK + ') (\\d+)$'), m => `Registrados desde el ${m[2]} de ${MON[m[1]]}`], [new RegExp('^([A-Z]{2,4}) at ([A-Z]{2,4})(?: · (.+))?$'), m => `${m[1]} en ${m[2]}${m[3] ? ' · ' + dEs(m[3]) : ''}`],
    [/^Line when logged · closing (.+)$/, m => `Línea al registrarse · cierre ${m[1]}`]);
  Object.assign(ES, { 'Since midday': 'Desde el mediodía', 'Drop again': 'Soltar otra vez', 'Over odds': 'Precio del Over', 'Under odds': 'Precio del Under', 'proj #': 'proy. #', 'line #': 'línea #', '# over #. Hard Rock asks #.': '# sobre #. Hard Rock pide #.',
    "Books' chance": 'Prob. casas', "Desk's chance": 'Prob. mesa', 'Break-even': 'Equilibrio', 'The 10,000 drop': 'La caída de 10,000' });
  RX.unshift([/^Credit memo · (NBA|NFL)$/, m => `Memo de crédito · ${m[1]}`], [/^([\d-]+) in ([\d-]+) · needs ([\d.%]+)$/, m => `${m[1]} en ${m[2]} · necesita ${m[3]}`],
    [new RegExp('^(' + MK + ') (\\d+), ([\\d:]+ [AP]M) ET$'), m => `${m[2]} de ${MON[m[1]]}, ${m[3]} ET`]);
  Object.assign(ES, { "Nothing on the belt yet. Pick legs from the list: a team to win, a spread, a total or a player's line.": 'Todavía no hay nada en la banda. Elige selecciones de la lista: un equipo a ganar, un spread, un total o la línea de un jugador.',
    'Total, open to now': 'Total, de la apertura a ahora', 'first line of the day, one unit, no stake': 'primera línea del día, una unidad, sin apuesta', '# teams · move is against a week ago': '# equipos · el movimiento es frente a hace una semana',
    'Average rating of the opponents played': 'Rating promedio de los rivales enfrentados', 'fixed before it started': 'fijado antes de empezar', 'every game, priced from earlier games only': 'cada juego, con precio solo a partir de juegos anteriores',
    'every line logged once, graded the next morning': 'cada línea registrada una vez, calificada a la mañana siguiente' });
  RX.unshift([new RegExp('^tracking only, since (' + MK + ') (\\d+)$'), m => `solo seguimiento, desde el ${m[2]} de ${MON[m[1]]}`]);
  Object.assign(ES, { 'Show all # paper picks': 'Mostrar los # picks en papel' });
  /* v4.27.0 college prop picks on the Desk and the Record (cbb.js). Display only. */
  Object.assign(ES, {
    /* v4.30.0 college pick grades and the pick ticket (cbb.js). Display only. */
    "Model's chance": 'Prob. modelo', 'Gap': 'Brecha', 'Stake': 'Monto', 'Staked': 'Apostado', 'Grades': 'Notas',
    'One unit': 'Una unidad', 'Three quarters of a unit': 'Tres cuartos de unidad', 'Half a unit': 'Media unidad', 'A quarter of a unit': 'Un cuarto de unidad',
    '# on paper': '# en papel', 'flat, logged before grades': 'fija, registrada antes de las notas', 'finished with #': 'terminó con #',
    'Model projects # against a line of #': 'El modelo proyecta # contra una línea de #',
    'first line seen · graded A to AAA · paper stakes': 'primera línea vista · nota de A a AAA · montos en papel',
    'Player prop picks on paper, graded A to AAA and staked by grade': 'Picks de props en papel, con nota de A a AAA y monto según la nota',
    '# or more apart · one unit': '# o más de diferencia · una unidad', '# to # apart · three quarters of a unit': '# a # de diferencia · tres cuartos de unidad', '# to # apart · half a unit': '# a # de diferencia · media unidad',
    '## at one unit each · # units': '## a una unidad cada uno · # unidades', 'At its stake: ## · # units': 'Con su monto: ## · # unidades', 'At its stake: none graded yet': 'Con su monto: ninguno calificado aún',
    'staked since Dec #': 'con monto desde el # de dic.', 'staked since Jan #': 'con monto desde el # de ene.', 'stakes start with the next picks logged': 'los montos empiezan con los próximos picks',
    'Prop picks are player prop lines where the model rates its side # or more above the books. Each is logged once at the first line seen and never changed. The grade is the size of that gap: A from #, AA from #, AAA from #, staked at half a unit, three quarters and one unit on paper. Spread picks are off the page while the game model is reworked. College is still in testing and no money is staked.':
      'Los picks de props son líneas de props de jugadores donde el modelo ve su lado # o más por encima de las casas. Cada uno se registra una vez en la primera línea vista y nunca se cambia. La nota es el tamaño de esa brecha: A desde #, AA desde #, AAA desde #, con media unidad, tres cuartos y una unidad en papel. Los picks de spread están fuera de la página mientras se rehace el modelo de juegos. El universitario sigue a prueba y no se apuesta dinero.',
    "Every college prop line the books post is logged once, at the first line seen, with the model's side and the price. A line is a pick when the model rates its side # or more above the books' chance with the house cut taken out. Each pick gets a grade from the size of that gap and a paper stake from the grade: A from # is half a unit, AA from # is three quarters, AAA from # is one unit. A pick keeps the grade and stake it was logged with. Results come from the box score the next morning. A player who does not play is void. Paper only: no money is staked.":
      'Cada línea de props universitarios que publican las casas se registra una vez, en la primera línea vista, con el lado del modelo y el precio. Una línea es un pick cuando el modelo ve su lado # o más por encima de la probabilidad de las casas sin su comisión. Cada pick recibe una nota según el tamaño de esa brecha y un monto en papel según la nota: A desde # es media unidad, AA desde # son tres cuartos, AAA desde # es una unidad. Un pick conserva la nota y el monto con que se registró. Los resultados salen del box score a la mañana siguiente. Si el jugador no juega, se anula. Solo en papel: no se apuesta dinero.',
    'The grades were set on Dec # from the record at one unit each, so the first line under each grade is how they were chosen, not a test of them. The test is the second line: picks logged with a grade, at its stake.':
      'Las notas se fijaron el # de dic. con el récord a una unidad cada uno, así que la primera línea bajo cada nota muestra cómo se eligieron, no una prueba. La prueba es la segunda línea: los picks registrados con nota, a su monto.',
    "Today's prop picks": 'Los picks de props de hoy', 'The latest prop picks': 'Los picks de props más recientes', 'No prop picks yet': 'Aún sin picks de props', 'first line seen, one unit, no stake': 'primera línea vista, una unidad, sin apuesta',
    'Today · # games · # prop picks · tracked, no stake': 'Hoy · # juegos · # picks de props · seguido, sin apuesta', 'Today · # games · # prop pick · tracked, no stake': 'Hoy · # juegos · # pick de props · seguido, sin apuesta',
    'Tomorrow · # games · # prop picks · tracked, no stake': 'Mañana · # juegos · # picks de props · seguido, sin apuesta', 'Tomorrow · # games · # prop pick · tracked, no stake': 'Mañana · # juegos · # pick de props · seguido, sin apuesta',
    'Prop picks, on paper': 'Picks de props, en papel', 'Every prop line': 'Cada línea de props', '# units · # open': '# unidades · # abiertos', '# open · graded each morning': '# abiertos · se califican cada mañana',
    'counted from the next run': 'se cuentan desde la próxima corrida', 'the model\u2019s side · # units': 'el lado del modelo · # unidades', 'logged once, graded each morning': 'se registra una vez, se califica cada mañana',
    'With props': 'Con props', 'Prop picks': 'Picks de props', 'Pick record': 'Récord de picks', 'Last time out': 'La última jornada', 'Show all # prop picks': 'Mostrar los # picks de props', 'Show all # results': 'Mostrar los # resultados',
    'Player prop lines where the model rates its side # or more above the books. Biggest gaps first.': 'Líneas de props de jugadores donde el modelo ve su lado # o más por encima de las casas. Primero las mayores diferencias.',
    'No line today has the model # or more above the books on its side.': 'Hoy ninguna línea tiene al modelo # o más por encima de las casas en su lado.',
    'Books post college props on game day, for the bigger games. Picks are logged with the late morning and evening pulls, once, and never changed.': 'Las casas publican props universitarios el día del juego, para los juegos más grandes. Los picks se registran con las consultas de media mañana y de la tarde, una sola vez, y nunca se cambian.',
    'Prop picks start with the next run of the day.': 'Los picks de props empiezan con la próxima corrida del día.', 'Loading the prop picks.': 'Cargando los picks de props.', 'The props file did not load. It comes back with the next build.': 'El archivo de props no cargó. Vuelve con la próxima actualización.',
    'Model # · # · books #': 'Modelo # · # · casas #', '# apart': '# de diferencia', 'Every prop line the books posted': 'Cada línea de props que publicaron las casas', "the model's score, no pick": 'el marcador del modelo, sin pick',
    'Prop picks are player prop lines where the model rates its side # or more above the books. Each is logged once at the first line seen, one unit, and never changed. Spread picks are off the page while the game model is reworked. College is still in testing and nothing here is staked.':
      'Los picks de props son líneas de props de jugadores donde el modelo ve su lado # o más por encima de las casas. Cada uno se registra una vez en la primera línea vista, una unidad, y nunca se cambia. Los picks de spread están fuera de la página mientras se rehace el modelo de juegos. El universitario sigue a prueba y aquí no se apuesta nada.',
    'Player prop picks on paper, one unit a pick, no stake': 'Picks de props en papel, una unidad por pick, sin apuesta', 'rule written down Dec #': 'regla escrita el # de dic',
    "Every college prop line the books post is logged once, at the first line seen, with the model's side and the price. A line is a pick when the model rates its side # or more above the books' chance with the house cut taken out. One unit a pick, graded from the box score the next morning. A player who does not play is void. Nothing is staked.":
      'Cada línea de props universitarios que publican las casas se registra una vez, en la primera línea vista, con el lado del modelo y el precio. Una línea es un pick cuando el modelo ve su lado # o más por encima de la probabilidad de las casas sin su comisión. Una unidad por pick, calificado con el box score a la mañana siguiente. Si el jugador no juega, se anula. No se apuesta nada.',
    'At Hard Rock\u2019s price': 'Al precio de Hard Rock', 'picks where Hard Rock posted the line': 'picks donde Hard Rock publicó la línea', 'Unders': 'Unders', 'Overs': 'Overs', 'none graded yet': 'ninguno calificado aún',
    'Every line logged': 'Cada línea registrada', 'average miss in ## · his season average #': 'error medio en ## · su promedio de temporada #', 'Open picks': 'Picks abiertos', 'graded from the box score each morning': 'se califican con el box score cada mañana',
    "No past college prop lines existed to test against, so every line the books post has been logged on paper since Dec # and graded. The read planned at # graded lines was done on Dec #. The picks are ahead, and nearly all of them are unders, because the books' lines have run a little high. The model's own chances are too sure of themselves at the extremes, and the Hard Rock sample is still small, so this stays a paper record.":
      'No existían líneas pasadas de props universitarios para probar, así que cada línea que publican las casas se registra en papel desde el # de dic y se califica. La lectura prevista a las # líneas calificadas se hizo el # de dic. Los picks van arriba y casi todos son unders, porque las líneas de las casas han salido un poco altas. Las probabilidades del propio modelo son demasiado confiadas en los extremos y la muestra de Hard Rock todavía es pequeña, así que esto sigue siendo un récord en papel.',
    'Latest results': 'Últimos resultados', 'most recent first': 'los más recientes primero', 'Every line, by how far apart': 'Cada línea, según la diferencia', "the model's side at the price logged": 'el lado del modelo al precio registrado',
    'Books higher than the model': 'Las casas por encima del modelo', '# to # apart': 'de # a # de diferencia', '# or more apart': 'a # o más',
    'The spread test, off the page while the model is reworked': 'La prueba de spread, fuera de la página mientras se rehace el modelo',
    'The game model picks winners about as often as the favourite and misses the margin by a little more than the closing line. Against the closing spread its side is level with a coin flip, which is why no game is picked while it is reworked.':
      'El modelo de juegos acierta ganadores casi tanto como el favorito y falla el margen por un poco más que la línea de cierre. Contra el spread de cierre su lado está parejo con un volado, y por eso no se elige ningún juego mientras se rehace.',
    'Why spread picks are off the page.': 'Por qué los picks de spread están fuera de la página.',
    'Void': 'Anulado', 'The props record did not load. It comes back with the next build.': 'El récord de props no cargó. Vuelve con la próxima actualización.'
  });
  RX.unshift(
    [new RegExp('^(' + DK + '), (' + MK + ') (\\d+) · (\\d+) games · (\\d+) prop picks? · tracked, no stake$'), m => `${DAY[m[1]]}, ${m[3]} de ${MON[m[2]]} · ${m[4]} juegos · ${m[5]} ${m[5] === '1' ? 'pick' : 'picks'} de props · seguido, sin apuesta`],
    [new RegExp('^(' + DK + '), (' + MK + ') (\\d+)( · \\d+-\\d+)?$'), m => `${DAY[m[1]]}, ${m[3]} de ${MON[m[2]]}${m[4] || ''}`],
    [/^(\S+) (at|vs) (\S+)( · [\d:]+ [AP]M ET)?( · finished with [\d.]+)?( · \d+% apart)?$/, m => `${m[1]} ${m[2] === 'at' ? 'en' : 'vs'} ${m[3]}${m[4] || ''}${m[5] ? m[5].replace('finished with', 'terminó con') : ''}${m[6] ? m[6].replace('apart', 'de diferencia') : ''}`],
    [/^(Over|Under) ([\d.]+) (Points|Rebounds|Assists|Threes) · ([+\-−]?\d+) · (.+)$/, m => `${m[1]} ${m[2]} ${({ Points: 'puntos', Rebounds: 'rebotes', Assists: 'asistencias', Threes: 'triples' })[m[3]]} · ${m[4]} · ${m[5]}`],
    [/^The game model is being reworked \(Dec (\d+)\)\. This season its side is level with a coin flip against the closing spread, and the live paper test of its ([\d.]+)-point rule lost at the late morning line\. The test keeps logging every day so nothing is lost, and spread picks return only if a new version passes a test written down first\. Until then the picks on the college Desk are player props\.$/,
      m => `El modelo de juegos se está rehaciendo (${m[1]} de dic). Esta temporada su lado está parejo con un volado contra el spread de cierre, y la prueba en papel de su regla de ${m[2]} puntos perdió en la línea de media mañana. La prueba sigue registrando cada día para no perder nada, y los picks de spread vuelven solo si una versión nueva pasa una prueba escrita de antemano. Hasta entonces, los picks de la Mesa universitaria son props de jugadores.`],
    [/^Every Division I game on the slate with the model\u2019s projected score, spread, total and chance to win\. A game tagged \u201coff\u201d sits ([\d.]+) or more points from the book\u2019s spread\. Spreads and totals here are projections only: no game is picked while the game model is reworked\.$/,
      m => `Cada juego de División I de la cartelera con el marcador proyectado del modelo, el spread, el total y la probabilidad de ganar. Un juego marcado \u201cfuera\u201d está a ${m[1]} puntos o más del spread de la casa. Aquí los spreads y los totales son solo proyecciones: no se elige ningún juego mientras se rehace el modelo de juegos.`]
  );
  /* v4.22.0, found on later days' data */
  { const more = {
    'Minutes have swung a lot over his last five.': 'Sus minutos han variado mucho en los últimos cinco.', 'Target volume has been uneven lately.': 'Su volumen de objetivos ha sido irregular últimamente.', 'Carry volume has been uneven lately.': 'Su volumen de acarreos ha sido irregular últimamente.',
    'Missed his last game. His role on return is a guess.': 'Se perdió su último juego. Su rol al volver es una incógnita.', "Listed questionable on today's injury report. The desk will not bet him.": 'Aparece como dudoso en el reporte de lesiones de hoy. La mesa no lo apuesta.',
    'New starting quarterback this week. Passing game numbers are less certain.': 'Nuevo quarterback titular esta semana. Los números del juego aéreo son menos seguros.', 'Low count prop. One play swings it.': 'Prop de conteo bajo. Una jugada lo cambia.',
    'Thin history. Only # game on file.': 'Historial escaso. Solo # juego en archivo.', 'Thin history. Only # games on file.': 'Historial escaso. Solo # juegos en archivo.', 'Short history. # games on file.': 'Historial corto. # juegos en archivo.',
    'Spread is # points. A blowout can cut or pad volume.': 'El spread es de # puntos. Una paliza puede recortar o inflar el volumen.',
    '# · data trust #, see the notes below': '# · confianza en los datos #, ver las notas abajo', '# · no data warnings': '# · sin avisos de datos',
    'Any weather effect is already in the total the books post: this total has not moved from its opener.': 'Cualquier efecto del clima ya está en el total que publican las casas: este total no se ha movido desde su apertura.',
    'Any weather effect is already in the total the books post: there is no opening total on file for this one.': 'Cualquier efecto del clima ya está en el total que publican las casas: no hay total de apertura en archivo para este.',
    'Home-court games where the model is # or more points off Hard Rock’s spread, logged once at the first line of the day.': 'Juegos en cancha propia donde el modelo está a # puntos o más del spread de Hard Rock, registrados una vez en la primera línea del día.',
    'No home-court game is # or more points off Hard Rock’s spread right now.': 'Ningún juego en cancha propia está a # puntos o más del spread de Hard Rock en este momento.',
    'Book # · # higher · projection only, no totals picks': 'Casa # · # más alto · solo proyección, sin picks de totales', 'Book # · # lower · projection only, no totals picks': 'Casa # · # más bajo · solo proyección, sin picks de totales',
    "of this club's games in the # and # regular seasons. In those games, per game:": 'de los juegos de este equipo en las temporadas regulares # y #. En esos juegos, por juego:', 'OUT': 'FUERA', 'with the books': 'con las casas', 'HOW': 'CÓMO',
    'Every run has to land on a real team score.': 'Cada corrida tiene que caer en un marcador real de equipo.', 'That is the sim siding with the team total, not a read on any one player.': 'Eso es el sim poniéndose del lado del total del equipo, no una lectura sobre un jugador en particular.' };
    for (const k in more) if (ES[k] == null) ES[k] = more[k]; }
  TICK.push([/\bBOOK\b/g, 'CASA']);
  RX.unshift(
    [/^BOOK [A-Z].*$/, m => { let s = m[0]; for (const [re, es] of TICK) s = s.replace(re, es); return s; }],
    [/^Logged (.+?) ET at (.+) ([+\-−]?[\d.]+) \(([+\-−]?\d+)\)(?: · now (.+) ([+\-−]?[\d.]+))?$/, m => `Registrado ${m[1]} ET en ${m[2]} ${m[3]} (${m[4]})${m[5] ? ` · ahora ${m[5]} ${m[6]}` : ''}`],
    [/^Old forecast · as of (.+)$/, m => `Pronóstico viejo · al ${dEs(m[1])}`],
    [/^(\d+) games? this week sits? in the (.+?) group: (.+)\. The dashed mark is ([\d.%]+), break-even at ([+\-−]?\d+)\.$/, m => `${m[1]} ${m[1] === '1' ? 'juego de esta semana está' : 'juegos de esta semana están'} en el grupo de ${m[2].replace('wind', 'viento')}: ${m[3].replace(/ at /g, ' en ')}. La marca punteada es ${m[4]}, el punto de equilibrio a ${m[5]}.`],
    [/^: the (\d+) players with a points line add up to ([\d.]+) on the desk's numbers, against a team total of ([\d.]+) from the books\. Every run has to land on a real team score, so (\w+)'s scorers lean under here\. That is the sim siding with the team total, not a read on any one player\.$/, m => `: los ${m[1]} jugadores con línea de puntos suman ${m[2]} con los números de la mesa, frente a un total de equipo de ${m[3]} según las casas. Cada corrida tiene que caer en un marcador real de equipo, así que los anotadores de ${m[4]} se inclinan al under aquí. Eso es el sim poniéndose del lado del total del equipo, no una lectura sobre un jugador en particular.`],
    [/^((?:[A-Z(][\w.'’&()-]*)(?: [A-Z(][\w.'’&()-]*)*) at ((?:[A-Z(][\w.'’&()-]*)(?: [A-Z(][\w.'’&()-]*)*)$/, m => `${m[1]} en ${m[2]}`]
  );
  RX.unshift([/^(\d{4}-\d\d-\d\d) · started or finished$/, m => `${m[1]} · empezados o terminados`]);
  /* v4.22.0, states seen on the Dec 5 to Dec 7 builds */
  { const more = {
    "Today's paper picks": 'Los picks en papel de hoy', 'Yesterday finals': 'Finales de ayer', 'Today finals': 'Finales de hoy', 'Its yes vs books': 'Su sí contra las casas', 'Its no vs books': 'Su no contra las casas',
    "Mostly games with nothing (zero yards). The books' line and prices are compared as usual, but an average built from them is not meaningful.": 'Sobre todo juegos sin nada (cero yardas). La línea y los precios de las casas se comparan como siempre, pero un promedio armado con ellos no significa mucho.',
    'The desk is not betting this league while its model is rechecked.': 'La mesa no está apostando en esta liga mientras se revisa su modelo.', "The number here is the other books' view, not a pick.": 'El número de aquí es la visión de las otras casas, no un pick.',
    'The model alone: no market number for this prop.': 'Solo el modelo: no hay número de mercado para este prop.', 'The model alone: no market number for this prop at the line you set.': 'Solo el modelo: no hay número de mercado para este prop en la línea que pusiste.',
    'The model on its own is too far from the market to trust.': 'El modelo por sí solo está demasiado lejos del mercado para confiar.', 'That is usually news or a role change the model has not seen.': 'Eso suele ser una noticia o un cambio de rol que el modelo no ha visto.', 'On hold until you check.': 'En espera hasta que lo revises.' };
    for (const k in more) if (ES[k] == null) ES[k] = more[k]; }
  const RTC = { 'thin edge': 'ventaja corta', 'haircut': 'recorte por confianza', 'cap': 'tope del día', 'price': 'precio fuera de rango', 'questionable': 'dudoso', 'role unknown': 'rol desconocido', 'hold: news?': 'en espera: ¿noticia?', 'no second book': 'sin segunda casa', 'thin file': 'poco historial', 'minutes': 'minutos', 'paused': 'en pausa', 'on trial': 'a prueba', 'no line': 'sin línea' };
  RX.unshift(
    [/^Would not be picked now: (.+)$/, m => `Hoy no se elegiría: ${RTC[m[1]] || m[1]}`],
    [/^(On hold: verify|Approve:|Value:|Watch:) (Over|Under|Yes|No)( [\d.]+)?$/, m => `${{ 'On hold: verify': 'En espera: verificar', 'Approve:': 'Aprobar:', 'Value:': 'Valor:', 'Watch:': 'Seguir:' }[m[1]]} ${m[2] === 'Yes' ? 'Sí' : m[2]}${m[3] || ''}`],
    [/^(In|Not in) tonight's starting five \((expected|confirmed) by the team\) after (coming off the bench|starting) last game\. His minutes are projected about (\d+%) (higher|lower) for it\.$/, m => `${m[1] === 'In' ? 'En' : 'Fuera de'} el quinteto inicial de esta noche (${m[2] === 'expected' ? 'previsto' : 'confirmado'} por el equipo) después de ${m[3] === 'starting' ? 'ser titular' : 'salir de la banca'} el último juego. Por eso sus minutos se proyectan cerca de ${m[4]} más ${m[5] === 'higher' ? 'altos' : 'bajos'}.`],
    [new RegExp('^(@|vs) (\\S+) · (Tonight|Today|Tomorrow) ([\\d:]+ [AP]M)$'), m => `${m[1]} ${m[2]} · ${dEs(m[3])} ${m[4]}`],
    [new RegExp('^(' + DK + '), (' + MK + ') (\\d+) · (\\d+) games · (\\d+) paper picks? · tracked, no stake$'), m => `${DAY[m[1]]}, ${m[3]} de ${MON[m[2]]} · ${m[4]} juegos · ${m[5]} ${m[5] === '1' ? 'pick' : 'picks'} en papel · seguido, sin apuesta`],
    [new RegExp('^(' + DK + '), (' + MK + ') (\\d+) · ([\\d:]+ [AP]M ET)( · Neutral site)?$'), m => `${DAY[m[1]]}, ${m[3]} de ${MON[m[2]]} · ${m[4]}${m[5] ? ' · Sede neutral' : ''}`]
  );
  /* v4.22.1 Spanish for what the check of 4.22.0 found still in English: the backs of the record tiles, the retest label, market
     names in the Board's All view, the packed Parlay ticket and the Sim's parlay bar, Games lines, research labels, the Stress test
     sentences and the college pages. */
  Object.assign(ES, {
    'On paper': 'En papel', '# on # bets at # a unit': '# en # apuestas a # la unidad', '# staked': '# apostados', 'no graded bets yet': 'aún no hay apuestas calificadas',
    'units # · best bets ##': 'unidades # · mejores apuestas ##', 'none graded yet · best bets ##': 'ninguna calificada aún · mejores apuestas ##',
    'at the average price paid': 'al precio medio pagado', 'Break even': 'Punto de equilibrio', 'Market move': 'Movimiento del mercado',
    'points toward the bet, on average': 'puntos a favor de la apuesta, en promedio', 'tracking starts with the next card': 'el seguimiento empieza con la próxima cartelera',
    'points': 'puntos', 'rebounds': 'rebotes', 'assists': 'asistencias', 'threes made': 'triples anotados', 'passing yards': 'yardas por pase', 'pass attempts': 'intentos de pase',
    'completions': 'pases completos', 'passing tds': 'TD por pase', 'rushing yards': 'yardas por tierra', 'rush attempts': 'acarreos', 'receptions': 'recepciones',
    'receiving yards': 'yardas por recepción', 'anytime touchdown': 'touchdown en cualquier momento',
    'no move since the open': 'sin movimiento desde la apertura', 'vs books': 'vs casas', 'Its over vs books': 'Su Over vs casas', 'Its under vs books': 'Su Under vs casas',
    'Its yes vs books': 'Su sí vs casas', 'Its no vs books': 'Su no vs casas', 'Books say': 'Las casas dicen', 'zero-heavy': 'muchos ceros',
    'Normal week': 'Semana normal', 'Short week': 'Semana corta', 'Extra rest': 'Descanso extra', '# day rest': '# día de descanso', '#+ days rest': '#+ días de descanso',
    'Split': 'Situación', 'Avg': 'Prom.', 'Every split': 'Todas las situaciones', 'tonight': 'esta noche', 'Scored in': 'Anotó en', 'Overs in domes': 'Overs en estadios techados',
    'Reduce Motion is on, so they are off now.': 'Reducir movimiento está activado, así que ahora están apagados.', 'Reduce Motion is on.': 'Reducir movimiento está activado.',
    'He takes minutes back from the men below.': 'Les quita minutos a los jugadores de abajo.', 'He takes touches back from the men below.': 'Les quita toques a los jugadores de abajo.',
    'No one moves by more than a fraction.': 'Nadie se mueve más que una fracción.', 'Teammate': 'Compañero', 'not in the desk lineup': 'no está en la alineación de la mesa',
    'thin sample': 'muestra corta', 'history agrees': 'la historia coincide', 'history says more': 'la historia dice más', 'history says less': 'la historia dice menos',
    '# without · # with': '# sin él · # con él',
    'The runs': 'Las corridas', 'Legs multiplied': 'Selecciones multiplicadas', 'Edge at the books': 'Ventaja en las casas', 'fair #': 'justo #', 'no two from one game': 'ninguna pareja del mismo juego',
    'singles multiplied, not a same-game price': 'sencillos multiplicados, no un precio de mismo juego', 'type the price you are offered': 'escribe el precio que te ofrecen',
    'Type the price you are offered to see the edge.': 'Escribe el precio que te ofrecen para ver la ventaja.', 'The runs make it fair at #.': 'Las corridas lo hacen justo en #.',
    'Clear slip': 'Vaciar boleta', 'Pack it on the Parlay tab': 'Armarlo en la pestaña Parlay', 'Open the Parlay tab': 'Abrir la pestaña Parlay',
    'Hit together': 'Salen juntas', "of the game's # runs": 'de las # corridas del juego', 'of the # runs kept from the game': 'de las # corridas guardadas del juego', 'each game from its runs, games multiplied': 'cada juego desde sus corridas, juegos multiplicados',
    'legs multiplied: #': 'selecciones multiplicadas: #', 'The single prices multiply to #, but a book prices legs from one game together and pays less.': 'Los precios sencillos multiplicados dan #, pero una casa cotiza juntas las selecciones de un mismo juego y paga menos.',
    'The books price # of the # legs, so there is no books total to hold it against.': 'Las casas cotizan # de las # selecciones, así que no hay un total de las casas con qué compararlo.',
    'Type the price you are offered under the slip to see the edge at it.': 'Escribe debajo de la boleta el precio que te ofrecen para ver la ventaja a ese precio.', 'It breaks even at #.': 'Sale a mano en #.',
    'Packed': 'Armado', 'Good price': 'Buen precio', 'Short price': 'Precio corto', 'Pack again': 'Armar de nuevo', 'Pack it': 'Armarlo', 'Packing': 'Armando', 'Pack it again': 'Armarlo de nuevo',
    'Packed. Clear to start over': 'Armado. Vacía la boleta para empezar de nuevo', 'Add legs for a new ticket': 'Agrega selecciones para un boleto nuevo', 'Up to # legs': 'Hasta # selecciones',
    'One more leg to pack': 'Falta una selección para armar', 'Full: a new leg bumps the oldest': 'Lleno: una selección nueva saca a la más vieja', '# more fit': 'caben # más',
    'Start over': 'Empezar de nuevo', 'The slip has changed since this was packed.': 'La boleta cambió desde que se armó.',
    'game': 'juego', 'leg': 'selección', 'legs': 'selecciones', 'To the press': 'A la prensa', 'leg · #': 'selección · #', 'legs · #': 'selecciones · #',
    'Projected': 'Proyectado', 'Projected · line': 'Proyectado · línea', '# off': '# de diferencia',
    "Every Hard Rock moneyline, spread and total, ranked by estimated return against the fair price the rest of the market implies.": "Cada moneyline, spread y total de Hard Rock, ordenado por retorno estimado frente al precio justo que implica el resto del mercado.",
    'Game prices come with the late morning run.': 'Los precios de los juegos llegan con la corrida de media mañana.', 'No Hard Rock game prices on file for this league yet.': 'Todavía no hay precios de juegos de Hard Rock para esta liga.',
    'Nothing to check yet.': 'Todavía no hay nada que revisar.', 'Player props': 'Props de jugadores', 'College slate': 'Cartelera universitaria', 'Rankings · Matchup': 'Clasificación · Duelo', "today's ratings": 'ratings de hoy',
    '# a carry': '# por acarreo', '#+ off': '#+ de diferencia', '#rd down %': '% en #.er down', 'Leans over': 'Se inclina al Over', 'Leans under': 'Se inclina al Under', 'Our ratings #': 'Nuestros ratings #',
    'Red zone TD %': '% de TD en zona roja', 'Red zone TDs': 'TD en zona roja', 'Three-point %': '% de triples', 'Threes tried': 'Triples intentados', 'left': 'izquierda', 'middle': 'centro', 'right': 'derecha',
    'Threes made per # min': 'Triples anotados por # min',
    'book consensus': 'consenso de casas', '# apart': '# de diferencia', 'Neutral site': 'Sede neutral',
    'Model against the book': 'El modelo contra la casa',
  });
  Object.assign(BL, {
    'Legs from the same game hit together {} as often as multiplying them says.': 'Las selecciones del mismo juego salen juntas {} tan seguido como dice multiplicarlas.',
    'Books # (implied #): {} per # on the runs.': 'Casas # (implícito #): {} por cada # según las corridas.',
    'At your #: {} per #. It breaks even at #.': 'A tu #: {} por cada #. Sale a mano en #.',
    '{} # legs · # · {} together': '{} # selecciones · # · {} juntas', '{} # leg · #': '{} # selección · #',
    "He missed {} of this club's games in the ## and ## seasons. In those games, per game:": 'Se perdió {} de los juegos de este equipo en las temporadas ## y ##. En esos juegos, por juego:',
    'He has played {} games for this club in the ## and ## seasons, and missed #. With him back, going by those games, per game:': 'Ha jugado {} juegos para este equipo en las temporadas ## y ## y se perdió #. Con él de vuelta, según esos juegos, por juego:',
    "He missed {} of this club's games in the last two seasons. In those games, per game:": 'Se perdió {} de los juegos de este equipo en las dos últimas temporadas. En esos juegos, por juego:',
    'He has played {} games for this club in the last two seasons, and missed #. With him back, going by those games, per game:': 'Ha jugado {} juegos para este equipo en las dos últimas temporadas y se perdió #. Con él de vuelta, según esos juegos, por juego:',
  });
  const legsEs = n => `${n} ${n === '1' ? 'selección' : 'selecciones'}`, gamesEs = n => `${n} ${n === '1' ? 'juego' : 'juegos'}`;
  const seasonsEs = s => s === 'last two seasons' ? 'las dos últimas temporadas' : s.replace(/^(\S+) and (\S+) seasons$/, 'las temporadas $1 y $2');
  const byEs2 = s => s.replace(/ · ((?:covered|missed) by [\d.]+|push)$/i, (_, b) => ' · ' + byEs(b));
  const byEs = s => /^push$/i.test(s) ? (s[0] === 'P' ? 'Empate (push)' : 'empate (push)') : s.replace(/^Covered by ([\d.]+)$/, 'Cubrió por $1').replace(/^Missed by ([\d.]+)$/, 'Falló por $1').replace(/^covered by ([\d.]+)$/, 'cubrió por $1').replace(/^missed by ([\d.]+)$/, 'falló por $1');
  const cbTail = { ' · neutral floor, never a paper pick': ' · cancha neutral, nunca un pick en papel', ' · paper picks start in December': ' · los picks en papel empiezan en diciembre', ' · no Hard Rock line, never a paper pick': ' · sin línea de Hard Rock, nunca un pick en papel' };
  cbTail[' · projection only'] = ' · solo proyección';      // v4.27.0
  const dayEs = s => ({ Today: 'Hoy', Tomorrow: 'Mañana', Yesterday: 'Ayer' })[s] || null;
  RX.unshift(
    [/^Simulated (\d{4}-\d\d-\d\d) (.+)$/, m => `Simulado el ${m[1]} ${m[2]}`],
    [/^(.+) sits$/, m => `${m[1]} no juega`],
    [/^Retest · (.+)$/, m => `Nueva prueba · ${m[1]}`],
    [/^No\. (\d+-\d+)$/, m => `N.º ${m[1]}`], [/^No\. (\d+) · (.+)$/, m => `N.º ${m[1]} · ${m[2]}`],
    [/^([\d.]+) toward (\S+)( · our side| · away from our side)?$/, m => `${m[1]} hacia ${m[2]}${m[3] ? (m[3] === ' · our side' ? ' · nuestro lado' : ' · contra nuestro lado') : ''}`],
    [/^(?:Total |favourite |opener: ).*$/, m => { const o = []; for (const x of m[0].split(' · ')) { let q;
      if ((q = /^Total ([\d.]+) → ([\d.]+) \((up|down) ([\d.]+)\)$/.exec(x))) o.push(`Total ${q[1]} → ${q[2]} (${q[3] === 'up' ? 'sube' : 'baja'} ${q[4]})`);
      else if ((q = /^Total ([\d.]+), no move$/.exec(x))) o.push(`Total ${q[1]}, sin movimiento`);
      else if ((q = /^favourite (pushed through|pulled back to) ([\d.]+)$/.exec(x))) o.push(`el favorito ${q[1] === 'pushed through' ? 'pasó de' : 'volvió a'} ${q[2]}`);
      else if ((q = /^opener: (.*)$/.exec(x))) o.push(`apertura: ${q[1].replace(/^first pull\b/, 'primera consulta')}`); else return null; } return o.join(' · '); }],
    [/^Closing (\S+) (.+)$/, m => `Cierre ${m[1]} ${m[2]}`],
    [/^(Out|Doubtful)( · .+)?$/, m => `${m[1] === 'Out' ? 'Baja' : 'Dudoso'}${m[2] || ''}`],
    [/^([+\-−]?\d+) vs all$/, m => `${m[1]} vs todos`],
    [/^(.+) over ([\d.]+)( · books)? · (.+ (?:@|at) .+)$/, m => { const n = core(m[1]) || m[1]; return `${n} Over ${m[2]}${m[3] ? ' · casas' : ''} · ${m[4]}`; }],
    [/^Parlay · (\d+) legs?(?: · (\d+) games)?$/, m => `Parlay · ${legsEs(m[1])}${m[2] ? ' · ' + gamesEs(m[2]) : ''}`],
    [/^runs ([\d.]+)x that$/, m => `las corridas, ${m[1]}x eso`],
    [/^Pack your (\d+) legs?$/, m => `Arma ${m[1] === '1' ? 'tu' : 'tus'} ${legsEs(m[1])}`],
    [/^(legs?) · (\d+) games$/, m => `${m[1] === 'leg' ? 'selección' : 'selecciones'} · ${gamesEs(m[2])}`],
    [/^(.+) (over|under) ([\d.]+) ((?:rec|rush|pass) yds|rec|pts|reb|ast|3pm|pra|cmp|pass att|rush att|pass td)$/i, m => `${m[1]} ${m[2][0].toUpperCase() + m[2].slice(1).toLowerCase()} ${m[3]} ${m[4]}`],
    [/^sat last game: (.+)$/, m => `no jugó el último: ${m[1] === 'none' ? 'ninguno' : m[1]}`],
    [/^(?!First line|Logged )(.+?) at (.+?)((?: · \d+-\d+ · .+?)?)( · (?:closed|now) .+)$/, m => `${m[1]} en ${m[2]}${m[3] ? byEs2(m[3]) : ''}${m[4].replace(/^ · closed /, ' · cerró ').replace(/^ · now /, ' · ahora ')}`],
    [/^(?!First line|Logged )(.+?) at (.+?) · (\d+-\d+) · ((?:covered|missed) by [\d.]+|push)$/i, m => `${m[1]} en ${m[2]} · ${m[3]} · ${byEs(m[4])}`],
    [/^Logged (\S+) ET at (.+?)( \([+\-−]?\d+\))?( · now .+)?$/, m => `Registrado ${m[1]} ET a ${m[2]}${m[3] || ''}${m[4] ? ' · ahora ' + m[4].slice(7) : ''}`],
    [/^Parlay ticket · No\. (\S+)$/, m => `Boleto de Parlay · N.º ${m[1]}`],
    [/^(\d+) legs · (?:(\d+) games|one game)$/, m => `${legsEs(m[1])} · ${m[2] ? gamesEs(m[2]) : 'un juego'}`],
    [new RegExp('^(NBA|NFL) · runs of (' + MK + ') (\\d+)(?:, (.+))?$'), m => `${m[1]} · corridas del ${md2(m[2], m[3])}${m[4] ? ', ' + m[4] : ''}`],
    [/^No games without him for this club in the (.+), so there is nothing to check the shift against\.$/, m => `No hay juegos sin él para este equipo en ${seasonsEs(m[1])}, así que no hay con qué comparar el cambio.`],
    [/^(Today|Tomorrow|Yesterday)( · [\d:]+ [AP]M ET)?( · Neutral site)?$/, m => `${dayEs(m[1])}${m[2] || ''}${m[3] ? ' · Sede neutral' : ''}`],
    [/^Model (.+?) ([+\-−]?[\d.]+|PK) · ([\d.]+) apart( · .+)?$/, m => { const t = m[4] ? cbTail[m[4]] : ''; return t == null ? null : `Modelo ${m[1]} ${m[2]} · ${m[3]} de diferencia${t}`; }],
    [/^(\d+) books?$/, m => `${m[1]} ${m[1] === '1' ? 'casa' : 'casas'}`],
    [/^The model's side at the closing line · (.+)$/, m => `El lado del modelo en la línea de cierre · ${byEs(m[1])}`],
    [/^Model had (.+) by ([\d.]+)$/, m => `El modelo tenía a ${m[1]} por ${m[2]}`],
    [/^First line, (\S+) ET( at \S+)? · (Covered by [\d.]+|Missed by [\d.]+|Push)( · closed .+)?$/, m => `Primera línea, ${m[1]} ET${m[2] ? ' a ' + m[2].slice(4) : ''} · ${byEs(m[3])}${m[4] ? ' · cerró ' + m[4].slice(10) : ''}`],
    [/^Model · final (\d+)( · closing [\d.]+)?$/, m => `Modelo · final ${m[1]}${m[2] ? ' · cierre ' + m[2].slice(11) : ''}`],
    [/^Model ([\d.]+) · ([\d.]+%) · fair (\S+) · books ([\d.]+%)$/, m => `Modelo ${m[1]} · ${m[2]} · justo ${m[3]} · casas ${m[4]}`],
  );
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
  /* v4.22.2 Spanish for what the check of 4.22.1 found still in English: the Stress banner on the Board, the NFL memo rows, the packed
     Parlay ticket's lead line, the college Hit and Miss chips and a few labels. Lean is kept as a betting term. */
  Object.assign(ES, {
    'Stress scenario on: # lineup change. Every number below reflects it.': 'Escenario de estrés activo: # cambio de alineación. Todos los números de abajo lo reflejan.',
    'Stress scenario on: # lineup changes. Every number below reflects it.': 'Escenario de estrés activo: # cambios de alineación. Todos los números de abajo lo reflejan.',
    'Team carries': 'Acarreos del equipo',
    'His share of carries': 'Su parte de los acarreos',
    'Carries': 'Acarreos',
    'Expected touchdowns': 'Touchdowns esperados',
    'His share of dropbacks': 'Su parte de los dropbacks',
    'Completion rate': 'Tasa de pases completos',
    'Yards per attempt': 'Yardas por intento',
    'No odds (optional)': 'Precio del No (opcional)',
    'All TDs': 'Todos los TD',
    'Props split': 'Props con situación',
    'Spots lean over': 'Situaciones hacia el Over',
    'Spots lean under': 'Situaciones hacia el Under',
    'Started': 'Titular',
    'No props in this market.': 'No hay props en este mercado.',
    'Hit': 'Acierto',
    'Miss': 'Fallo',
    'Off': 'Atq',
    'FAIR # · # LEGS': 'JUSTO # · # SELECCIONES',
    'FAIR # · # LEG': 'JUSTO # · # SELECCIÓN',
    '# HIT': '# ACIERTO',
    'FAIR #': 'JUSTO #',
    'no move': 'sin movimiento',
    'all years': 'todos los años',
    'recent': 'reciente',
  });
  Object.assign(ES, {
    'In': 'Juega',
    'Hit rate controls': 'Controles de tasa de acierto',
    'NBA hit rates': 'Tasas de acierto NBA',
    'NFL hit rates': 'Tasas de acierto NFL',
    'Hit rate filters': 'Filtros de tasa de acierto',
    'Hottest first': 'Los más calientes primero',
    'Coldest first': 'Los más fríos primero',
    'Split controls': 'Controles de situaciones',
    'Split filters': 'Filtros de situaciones',
    'Play': 'Reproducir',
    'Legs in the parlay': 'Selecciones del parlay',
    'Hard Rock grade': 'Nota de Hard Rock',
    'NFL game picks record': 'Récord de picks de juegos NFL',
    'NBA game picks record': 'Récord de picks de juegos NBA',
    'Lower line': 'Bajar la línea',
    'Raise line': 'Subir la línea',
    'Parlay ticket': 'Boleto de parlay',
    'Latest tickets': 'Últimos boletos',
    'Market grade controls': 'Controles de notas de mercado',
    'Season replay': 'Repetición de la temporada',
    'College picker record': 'Récord del modelo universitario',
  });
  /* v4.23: the strip's next run, and the season pieces on the Record */
  Object.assign(ES, {
    'Next run': 'Próxima corrida',
    'Lane': 'Carril',
    'in # min': 'en # min',
    'in # h # min': 'en # h # min',
    'The record': 'El récord',
    'NBA and NFL': 'NBA y NFL',
    'Every ticket the desk has logged, graded from the box score.': 'Cada boleto que la mesa ha registrado, calificado con el box score.',
    'The season, ticket by ticket': 'La temporada, boleto por boleto',
    'Every night': 'Cada noche',
    'Current run': 'Racha actual',
    'Best night': 'Mejor noche',
    'Worst night': 'Peor noche',
    'Nights up': 'Noches arriba',
    'nights that ended ahead': 'noches que terminaron arriba',
    'won the last #': 'ganó los últimos #',
    'lost the last #': 'perdió los últimos #',
    'won the last one': 'ganó el último',
    'lost the last one': 'perdió el último',
    'Won': 'Ganados',
    'Lost': 'Perdidos',
    '# shown · this page follows the league switch': '# a la vista · esta página sigue el cambio de liga',
    'The season is on the Record {}': 'La temporada está en el Récord {}',
    'No ticket in this league matches. The banners and the line above count both leagues.': 'Ningún boleto de esta liga coincide. Los banderines y la línea de arriba cuentan las dos ligas.',
    'Mon': 'lun',
    'Tue': 'mar',
    'Wed': 'mié',
    'Thu': 'jue',
    'Fri': 'vie',
    'Sat': 'sáb',
    'Sun': 'dom',
    'up': 'arriba',
    'down · tap a night': 'abajo · toca una noche',
  });
  RX.unshift(
    [/^Remove (.+)$/, m => `Quitar ${m[1]}`],
    [/^(Sat|Back in) · (.+)$/, m => `${m[1] === 'Sat' ? 'Fuera' : 'De vuelta'} · ${m[2]}`],
    [/^(\d+-\d+) · (all years|recent)$/, m => `${m[1]} · ${m[2] === 'recent' ? 'reciente' : 'todos los años'}`],
    [/^Total ([\d.]+), no move$/, m => `Total ${m[1]}, sin movimiento`],
    [/^Total ([\d.]+) → ([\d.]+) \((up|down) ([\d.]+)\)$/, m => `Total ${m[1]} → ${m[2]} (${m[3] === 'up' ? 'sube' : 'baja'} ${m[4]})`],
    [/^([A-Z]{1,3}) · (.+) · HOLD$/, m => `${m[1]} · ${m[2]} · EN ESPERA`],
    [/^(.+) · sat last game$/, m => `${m[1]} · no jugó el último`],
    [/^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{1,2}) · (\d+) graded$/, m => `${m[2]} de ${MON[m[1]]} · ${m[3]} calificados`],
    [/^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{1,2}) · (\d+-\d+)$/, m => `${m[2]} de ${MON[m[1]]} · ${m[3]}`],
    [/^high ([+\-−][\d.]+)$/, m => `máx. ${m[1]}`]
  );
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
