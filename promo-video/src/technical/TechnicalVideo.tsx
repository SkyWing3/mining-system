import { TransitionSeries } from "@remotion/transitions";
import { Sequence } from "remotion";
import { Code, Narration, Query, Scene, TitleCard } from "./Elements";
import { Action, Walkthrough } from "./Walkthrough";
import { LiveLevels } from "./LiveLevels";
import time from "./timing.json";

export const TECHNICAL_FPS = 24;
export const TECHNICAL_DURATION = Object.values(time).reduce((sum, length) => sum + length, 0);

const DEMO = "Interfaz del proyecto · Datos simulados";
const SOURCE = "Código del repositorio";
const MYSQL = "MySQL · Consultas ejecutadas sobre la demo";

export function TechnicalVideo() {
  return (
    <TransitionSeries name="Recorrido técnico">
      <TransitionSeries.Sequence name="Introducción" durationInFrames={time.intro}>
        <TitleCard />
        <Narration clip="intro" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Acceso y vista general" durationInFrames={time.dashboard}>
        <Scene chapter="FRONTEND" title="Ingreso y primer vistazo a la central" note={DEMO} walkthrough>
          <Walkthrough clip="dashboard">
            <Action from={0} duration={110}>Iniciar sesión como operador</Action>
            <Action from={110} duration={61}>Vista general</Action>
            <Action from={171} duration={79}>Estado de las manillas</Action>
            <Action from={250} duration={166}>Últimos reportes del equipo</Action>
          </Walkthrough>
        </Scene>
        <Narration clip="dashboard" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Telemetría en vivo" durationInFrames={time.live}>
        <LiveLevels />
        <Narration clip="live" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Historial de la manilla" durationInFrames={time.chart}>
        <Scene chapter="FRONTEND" title="Cómo consultar el historial de una manilla" note={DEMO} walkthrough>
          <Walkthrough clip="chart">
            <Action from={0} duration={62}>Abrir el gráfico de Manilla 01</Action>
            <Action from={62} duration={152}>Cambiar la variable y explorar la gráfica</Action>
            <Action from={214} duration={90}>Consultar la tabla de lecturas</Action>
            <Action from={304} duration={90}>Nueva lectura · 36.6 °C</Action>
          </Walkthrough>
        </Scene>
        <Narration clip="chart" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Mensajes y alertas" durationInFrames={time.messages}>
        <Scene chapter="FRONTEND" title="Cómo buscar reportes y revisar una alerta" note={DEMO} walkthrough>
          <Walkthrough clip="messages">
            <Action from={0} duration={110}>Abrir Mensajes</Action>
            <Action from={110} duration={148}>Buscar «derrumbe» y filtrar por prioridad</Action>
            <Action from={258} duration={114}>Abrir Alertas y revisar el reporte</Action>
            <Action from={372} duration={70}>Confirmar la revisión</Action>
          </Walkthrough>
        </Scene>
        <Narration clip="messages" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Mensajes de voz" durationInFrames={time.voice}>
        <Scene chapter="FRONTEND" title="Cómo reproducir y registrar un mensaje de voz" note={DEMO} walkthrough>
          <Walkthrough clip="voice">
            <Action from={0} duration={140}>Abrir Voz</Action>
            <Action from={140} duration={132}>Reproducir el mensaje del Frente este</Action>
            <Action from={272} duration={123}>Marcar como escuchado y consultar el registro</Action>
          </Walkthrough>
        </Scene>
        <Narration clip="voice" />
        <Narration clip="radio-demo" from={144} name="Mensaje de prueba de la manilla" />
        <Narration clip="voice-close" from={265} />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Ciclo de confirmación de un aviso" durationInFrames={time.notices}>
        <Scene chapter="FRONTEND" title="Cómo se envía y confirma un aviso" note={DEMO} walkthrough>
          <Walkthrough clip="notices">
            <Action from={0} duration={83}>Abrir el formulario de envío</Action>
            <Action from={83} duration={126}>Elegir «Volver a superficie» y Manilla 01</Action>
            <Action from={209} duration={103}>Enviar el aviso · Pendiente</Action>
            <Action from={312} duration={56}>La manilla confirma la recepción · Entregado</Action>
            <Action from={368} duration={76}>El minero confirma la lectura · Leído</Action>
          </Walkthrough>
        </Scene>
        <Narration clip="notices" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Gestión y auditoría" durationInFrames={time.management}>
        <Scene chapter="FRONTEND" title="Cómo se gestionan usuarios y manillas" note={DEMO} walkthrough>
          <Walkthrough clip="management">
            <Action from={0} duration={189}>Filtrar Usuarios por el rol Minero</Action>
            <Action from={189} duration={165}>Consultar la zona y asignación de Manilla 01</Action>
            <Action from={354} duration={88}>Consultar el registro de Actividad</Action>
          </Walkthrough>
        </Scene>
        <Narration clip="management" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Rutas del servidor" durationInFrames={time.routes}>
        <Scene chapter="BACKEND" title="Rutas HTTP y canales en tiempo real" note={SOURCE}>
          <Sequence name="Fragmento inicial" durationInFrames={179} layout="none">
            <Code snippet="routes" focus={[40, 42]} label="API HTTP" detail="Los controladores atienden consultas y acciones de la central." />
          </Sequence>
          <Sequence name="WebSocket y SignalR" from={179} layout="none">
            <Code snippet="routes" focus={[43, 44]} label="Dos canales" detail="Las manillas envían tramas por WebSocket. El navegador se suscribe a SignalR." />
          </Sequence>
        </Scene>
        <Narration clip="routes" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Procesamiento de tramas" durationInFrames={time.device}>
        <Scene chapter="BACKEND" title="Cómo se procesa una trama de la manilla" note={SOURCE}>
          <Sequence name="Fragmento inicial" durationInFrames={144} layout="none">
            <Code snippet="device" focus={[33, 36]} label="Autenticación" detail="La credencial debe corresponder a una manilla activa." />
          </Sequence>
          <Sequence name="Selección de servicio y acuse" from={144} layout="none">
            <Code snippet="device" block={1} focus={[48, 58]} label="Evento → servicio" detail="Telemetría, mensajes y confirmaciones se procesan por separado y devuelven un ACK." />
          </Sequence>
        </Scene>
        <Narration clip="device" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Telemetría y persistencia" durationInFrames={time.telemetry}>
        <Scene chapter="BACKEND" title="De la lectura recibida al historial" note={SOURCE}>
          <Sequence name="Fragmento inicial" durationInFrames={180} layout="none">
            <Code snippet="telemetry" focus={[85, 91]} label="Lectura con contexto" detail="El servidor valida la trama y le añade el minero, la manilla y la zona." />
          </Sequence>
          <Sequence name="Guardado y publicación" from={180} durationInFrames={168} layout="none">
            <Code snippet="telemetry" block={1} focus={[115, 117]} label="Publicación en vivo" detail="La lectura más reciente queda en caché. SignalR la envía a los operadores conectados." />
          </Sequence>
          <Sequence name="Intervalo y transiciones" from={348} layout="none">
            <Code snippet="telemetry" focus={[101, 103]} label="Historial" detail="El intervalo predeterminado es de 10 s. Un cambio de nivel, minero, nombre de manilla o zona se registra de inmediato." />
          </Sequence>
        </Scene>
        <Narration clip="telemetry" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Suscripción del navegador" durationInFrames={time.realtime}>
        <Scene chapter="BACKEND Y FRONTEND" title="Cómo llega el evento al navegador" note={SOURCE}>
          <Sequence name="Fragmento inicial" durationInFrames={132} layout="none">
            <Code snippet="realtime" focus={[35, 39]} label="Conexión al hub" detail="El cliente React abre el canal y configura la reconexión automática." />
          </Sequence>
          <Sequence name="Eventos recibidos por React" from={132} layout="none">
            <Code snippet="realtime" focus={[41, 46]} label="Eventos → interfaz" detail="Cada tipo de evento activa su manejador de mensajes, lecturas, voz o avisos." />
          </Sequence>
        </Scene>
        <Narration clip="realtime" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Registro de reportes" durationInFrames={time["message-code"]}>
        <Scene chapter="BACKEND" title="Validación y registro de reportes" note={SOURCE}>
          <Sequence name="Fragmento inicial" durationInFrames={119} layout="none">
            <Code snippet="message" focus={[75, 82]} label="Catálogo de reportes" detail="El servidor valida el minero asignado, el código, el identificador y la fecha." />
          </Sequence>
          <Sequence name="Detección de reintentos" from={119} durationInFrames={158} layout="none">
            <Code snippet="message" focus={[86, 92]} label="Identificador único" detail="La combinación de manilla e identificador permite reconocer un reintento." />
          </Sequence>
          <Sequence name="Guardado y alerta al panel" from={277} layout="none">
            <Code snippet="message" block={1} focus={[106, 112]} label="Guardado y envío" detail="Si el reporte es nuevo, se registra y se publica MessageReceived." />
          </Sequence>
        </Scene>
        <Narration clip="message-code" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Almacenamiento de la grabación" durationInFrames={time["voice-code"]}>
        <Scene chapter="BACKEND" title="Almacenamiento de voz" note={SOURCE}>
          <Sequence name="Fragmento inicial" durationInFrames={176} layout="none">
            <Code snippet="voice" focus={[43, 51]} label="Archivo WAV" detail="El servidor valida la duración y escribe el audio en el directorio de voz." />
          </Sequence>
          <Sequence name="Metadatos en MySQL" from={176} durationInFrames={130} layout="none">
            <Code snippet="voice" focus={[53, 65]} label="Metadatos" detail="La fila conserva la ruta, el tamaño, la duración y el contexto de la grabación." />
          </Sequence>
          <Sequence name="Evento de voz" from={306} layout="none">
            <Code snippet="voice" block={1} focus={[87, 89]} label="Nueva grabación" detail="La notificación hace visible el registro en la sección Voz." />
          </Sequence>
        </Scene>
        <Narration clip="voice-code" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Migraciones y relaciones" durationInFrames={time["db-map"]}>
        <Scene chapter="BASE DE DATOS" title="Esquema y relaciones en MySQL" note={MYSQL}>
          <Sequence name="Fragmento inicial" durationInFrames={163} layout="none">
            <Code snippet="migrations" focus={[20, 20]} label="Migraciones" detail="Entity Framework Core aplica el esquema versionado al iniciar la aplicación." />
          </Sequence>
          <Sequence name="Claves foráneas" from={163} layout="none">
            <Query result="links" title="Claves foráneas del esquema aplicado" emphasize="Users" detail="Devices enlaza con Users. Las lecturas, los mensajes, los avisos y la voz enlazan con Devices. Events guarda la actividad." />
          </Sequence>
        </Scene>
        <Narration clip="db-map" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Registros reales de telemetría" durationInFrames={time["db-readings"]}>
        <Scene chapter="BASE DE DATOS" title="Readings · Historial de lecturas" note={MYSQL}>
          <Query result="readings" title="Últimas lecturas persistidas de Manilla 01" emphasize="danger" detail="La fila resaltada corresponde a la lectura de 39.5 °C que vimos en el panel. El historial conserva la zona y la persona asignada." />
        </Scene>
        <Narration clip="db-readings" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Registros reales de reportes y avisos" durationInFrames={time["db-messages"]}>
        <Scene chapter="BASE DE DATOS" title="Messages y Notices · Trazabilidad" note={MYSQL}>
          <Sequence name="Consulta inicial" durationInFrames={250} layout="none">
            <Query result="messages" title="Mensajes guardados y autor de la revisión" emphasize="COLLAPSE" detail="COLLAPSE corresponde a «Hay derrumbe». La revisión queda registrada con hora y autor." />
          </Sequence>
          <Sequence name="Recepción y lectura del aviso" from={250} layout="none">
            <Query result="notices" title="Avisos y sus confirmaciones" emphasize="SURFACE" detail="SURFACE corresponde a «Volver a superficie». El registro conserva cuándo se creó, se entregó y se leyó el aviso." />
          </Sequence>
        </Scene>
        <Narration clip="db-messages" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Índices y protección del historial" durationInFrames={time["db-integrity"]}>
        <Scene chapter="BASE DE DATOS" title="Índices y protección del historial" note="Entity Framework Core y MySQL">
          <Sequence name="Fragmento inicial" durationInFrames={144} layout="none">
            <Code snippet="indexes" focus={[65, 66]} label="Reportes únicos" detail="Un índice único asegura la combinación de manilla e identificador del reporte." />
          </Sequence>
          <Sequence name="Índice de lecturas" from={144} durationInFrames={143} layout="none">
            <Code snippet="indexes" block={1} focus={[85, 86]} label="Búsqueda por dispositivo" detail="El índice compuesto permite consultar el historial de una manilla por fecha de recepción." />
          </Sequence>
          <Sequence name="Triggers de MySQL" from={287} layout="none">
            <Query result="triggers" title="Disparadores activos sobre Readings" detail="MySQL impide borrar o modificar las filas de lecturas existentes." />
          </Sequence>
        </Scene>
        <Narration clip="db-integrity" />
      </TransitionSeries.Sequence>

      <TransitionSeries.Sequence name="Recapitulación" durationInFrames={time.outro}>
        <TitleCard closing />
        <Narration clip="outro" />
      </TransitionSeries.Sequence>
    </TransitionSeries>
  );
}
