/* Edytor Blockly Robot Studio. Programy są walidowane i uruchamiane wyłącznie w symulatorze. */
(() => {
  "use strict";

  const workspaceNode = document.getElementById("blockly-workspace");
  const outputNode = document.getElementById("visual-output");
  if (!workspaceNode) return;

  if (!window.Blockly) {
    if (outputNode) outputNode.textContent = "Blockly nie został załadowany. Sprawdź połączenie z internetem i odśwież aplikację.";
    return;
  }

  const emotions = [
    ["neutralna", "neutral"], ["radość", "radosc"], ["smutek", "smutek"],
    ["zdziwienie", "zdziwienie"], ["złość", "zlosc"], ["zauroczenie", "zauroczenie"],
    ["strach", "strach"], ["wstręt", "wstret"], ["wstyd", "wstyd"],
    ["zazdrość", "zazdrosc"], ["duma", "duma"], ["ulga", "ulga"],
    ["nadzieja", "nadzieja"], ["rozczarowanie", "rozczarowanie"],
    ["ekscytacja", "ekscytacja"], ["nostalgia", "nostalgia"]
  ];

  Blockly.Blocks.robot_start = {
    init() {
      this.appendDummyInput().appendField("kiedy program startuje");
      this.setNextStatement(true);
      this.setColour(210);
      this.setTooltip("Początek programu. W projekcie może być tylko jeden blok startu.");
    }
  };

  Blockly.Blocks.robot_wait = {
    init() {
      this.appendDummyInput().appendField("czekaj")
        .appendField(new Blockly.FieldNumber(1, 0, 30, 0.5), "SECONDS")
        .appendField("sekund");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(160);
    }
  };

  Blockly.Blocks.robot_if_distance = {
    init() {
      this.appendDummyInput().appendField("jeśli odległość jest mniejsza niż")
        .appendField(new Blockly.FieldNumber(20, 1, 500, 1), "CM")
        .appendField("cm");
      this.appendStatementInput("DO").appendField("wykonaj");
      this.appendStatementInput("ELSE").appendField("w przeciwnym razie");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(120);
      this.setTooltip("Wykonuje odpowiednią gałąź na podstawie testowej odległości czujnika.");
    }
  };

  Blockly.Blocks.robot_repeat = {
    init() {
      this.appendDummyInput().appendField("powtórz")
        .appendField(new Blockly.FieldNumber(3, 1, 20, 1), "TIMES")
        .appendField("razy");
      this.appendStatementInput("DO").appendField("wykonaj");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(135);
      this.setTooltip("Pętla symulacyjna. Maksymalnie 20 powtórzeń.");
    }
  };

  Blockly.Blocks.robot_emotion = {
    init() {
      this.appendDummyInput().appendField("ustaw emocję")
        .appendField(new Blockly.FieldDropdown(emotions), "EMOTION");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(285);
    }
  };

  Blockly.Blocks.robot_gaze = {
    init() {
      this.appendDummyInput().appendField("ustaw spojrzenie")
        .appendField(new Blockly.FieldNumber(0, -100, 100, 5), "OFFSET")
        .appendField("od środka");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(285);
    }
  };

  Blockly.Blocks.robot_motor_target = {
    init() {
      this.appendDummyInput().appendField("ustaw pozycję")
        .appendField(new Blockly.FieldDropdown([["prawe ramię", "3"], ["lewe ramię", "4"]]), "TARGET")
        .appendField(new Blockly.FieldDropdown([["bark", "0"], ["łokieć", "3"]]), "MOTOR")
        .appendField("na")
        .appendField(new Blockly.FieldNumber(15, -25, 25, 1), "ANGLE")
        .appendField("°");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(20);
      this.setTooltip("Wyłącznie symulacja. Ten blok nie wysyła poleceń do silników.");
    }
  };

  Blockly.Blocks.robot_stop = {
    init() {
      this.appendDummyInput().appendField("zatrzymaj program");
      this.setPreviousStatement(true);
      this.setColour(0);
      this.setTooltip("Kończy wykonywanie symulowanej sekwencji.");
    }
  };

  const defaultXml = '<xml xmlns="https://developers.google.com/blockly/xml">' +
    '<block type="robot_start" x="30" y="30"><next>' +
    '<block type="robot_if_distance"><field name="CM">20</field>' +
    '<statement name="DO"><block type="robot_emotion"><field name="EMOTION">radosc</field>' +
    '<next><block type="robot_gaze"><field name="OFFSET">15</field></block></next></block></statement>' +
    '<statement name="ELSE"><block type="robot_emotion"><field name="EMOTION">neutral</field></block></statement>' +
    '<next><block type="robot_stop"></block></next></block></next></block></xml>';

  const workspace = Blockly.inject(workspaceNode, {
    toolbox: document.getElementById("blockly-toolbox"),
    trashcan: true,
    sounds: false,
    renderer: "zelos",
    grid: { spacing: 20, length: 3, colour: "#344257", snap: true },
    zoom: { controls: true, wheel: true, startScale: 0.9, maxScale: 1.5, minScale: 0.45, scaleSpeed: 1.1 },
    move: { scrollbars: true, drag: true, wheel: true }
  });

  function loadXml(xmlText) {
    const dom = Blockly.utils.xml.textToDom(xmlText);
    workspace.clear();
    Blockly.Xml.domToWorkspace(dom, workspace);
    workspace.scrollCenter();
  }

  try {
    loadXml(localStorage.getItem("robot-studio-blockly-v2") || defaultXml);
  } catch {
    loadXml(defaultXml);
  }

  workspace.addChangeListener(event => {
    if (event.isUiEvent) return;
    try {
      localStorage.setItem("robot-studio-blockly-v2", Blockly.Xml.domToText(Blockly.Xml.workspaceToDom(workspace)));
    } catch {}
    const preview = document.getElementById("python-preview");
    if (preview && window.RobotBlocks) {
      try { preview.textContent = window.RobotBlocks.toPython(); }
      catch (error) { preview.textContent = "Nie można wygenerować kodu: " + error.message; }
    }
  });

  function compileChain(firstBlock, budget, depth) {
    const result = [];
    let block = firstBlock;
    while (block) {
      budget.count += 1;
      if (budget.count > 100) throw new Error("Program może zawierać maksymalnie 100 bloków.");
      if (depth > 8) throw new Error("Zagnieżdżenie bloków jest zbyt głębokie (maks. 8 poziomów).");

      let operation;
      switch (block.type) {
        case "robot_start":
          operation = { type: "start" };
          break;
        case "robot_wait":
          operation = { type: "wait", seconds: Number(block.getFieldValue("SECONDS")) };
          break;
        case "robot_if_distance":
          operation = {
            type: "if_distance_below",
            cm: Number(block.getFieldValue("CM")),
            then: compileChain(block.getInputTargetBlock("DO"), budget, depth + 1),
            else: compileChain(block.getInputTargetBlock("ELSE"), budget, depth + 1)
          };
          break;
        case "robot_repeat":
          operation = {
            type: "repeat",
            times: Number(block.getFieldValue("TIMES")),
            body: compileChain(block.getInputTargetBlock("DO"), budget, depth + 1)
          };
          break;
        case "robot_emotion":
          operation = { type: "set_emotion", emotion: block.getFieldValue("EMOTION") };
          break;
        case "robot_gaze":
          operation = { type: "gaze", offset: Number(block.getFieldValue("OFFSET")) };
          break;
        case "robot_motor_target":
          operation = {
            type: "motor_target",
            target: Number(block.getFieldValue("TARGET")),
            motor: Number(block.getFieldValue("MOTOR")),
            angle: Number(block.getFieldValue("ANGLE"))
          };
          break;
        case "robot_stop":
          operation = { type: "stop" };
          break;
        default:
          throw new Error("Nieobsługiwany blok: " + block.type);
      }
      result.push(operation);
      block = block.getNextBlock();
    }
    return result;
  }

  function toProgram() {
    const roots = workspace.getTopBlocks(true);
    const starts = roots.filter(block => block.type === "robot_start");
    if (starts.length !== 1) throw new Error("Program musi mieć dokładnie jeden blok startu.");
    if (roots.length !== 1) throw new Error("Odłączone bloki należy połączyć z blokiem startu albo usunąć.");
    return compileChain(starts[0], { count: 0 }, 0);
  }

  function download(name, content, type) {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
    URL.revokeObjectURL(url);
  }

  function pythonLines(operations, indent = 1) {
    const pad = "    ".repeat(indent);
    const lines = [];
    for (const operation of operations) {
      switch (operation.type) {
        case "start":
          lines.push(pad + "# Początek programu");
          break;
        case "wait":
          lines.push(pad + "time.sleep(" + Number(operation.seconds).toFixed(2).replace(/0+$/, "").replace(/\\.$/, "") + ")");
          break;
        case "set_emotion":
          lines.push(pad + "robot.emotion(" + JSON.stringify(operation.emotion) + ")");
          break;
        case "gaze":
          lines.push(pad + "robot.gaze(" + operation.offset + ")");
          break;
        case "motor_target":
          lines.push(pad + "robot.motor_target(" + operation.target + ", " + operation.motor + ", " + operation.angle + ")");
          break;
        case "stop":
          lines.push(pad + "robot.stop()");
          break;
        case "if_distance_below":
          lines.push(pad + "if distance_cm is not None and distance_cm < " + operation.cm + ":");
          lines.push(...(operation.then.length ? pythonLines(operation.then, indent + 1) : [pad + "    pass"]));
          lines.push(pad + "else:");
          lines.push(...(operation.else.length ? pythonLines(operation.else, indent + 1) : [pad + "    pass"]));
          break;
        case "repeat":
          lines.push(pad + "for _ in range(" + operation.times + "):");
          lines.push(...(operation.body.length ? pythonLines(operation.body, indent + 1) : [pad + "    pass"]));
          break;
      }
    }
    return lines;
  }

  function toPython() {
    const program = toProgram();
    return [
      "# Kod referencyjny Robot Studio — nie jest to Pybricks MicroPython.",
      "# Uruchomienie wymaga obiektu RobotControl przekazanego jako argument robot.",
      "# Ruch silników powinien przechodzić przez walidowany adapter i zgodę użytkownika.",
      "import time",
      "",
      "def run(robot, distance_cm=10):",
      ...pythonLines(program, 1),
      ""
    ].join("\\n");
  }

  window.RobotBlocks = {
    toProgram,
    toPython,
    resize() { Blockly.svgResize(workspace); },
    exportXml() {
      return Blockly.Xml.domToPrettyText(Blockly.Xml.workspaceToDom(workspace));
    },
    importXml(xmlText) {
      loadXml(xmlText);
    },
    downloadXml() {
      download("robot-studio-program.xml", this.exportXml(), "application/xml;charset=utf-8");
    },
    reset() {
      loadXml(defaultXml);
      try { localStorage.removeItem("robot-studio-blockly-v2"); } catch {}
    }
  };

  const exportButton = document.getElementById("visual-export");
  if (exportButton) exportButton.addEventListener("click", () => {
    try { window.RobotBlocks.downloadXml(); }
    catch (error) { if (outputNode) outputNode.textContent = "Błąd eksportu: " + error.message; }
  });

  const importButton = document.getElementById("visual-import");
  const importInput = document.getElementById("visual-import-file");
  if (importButton && importInput) {
    importButton.addEventListener("click", () => importInput.click());
    importInput.addEventListener("change", async () => {
      const file = importInput.files && importInput.files[0];
      if (!file) return;
      if (file.size > 1024 * 1024) {
        if (outputNode) outputNode.textContent = "Plik XML jest za duży (limit 1 MiB).";
        importInput.value = "";
        return;
      }
      try {
        window.RobotBlocks.importXml(await file.text());
        if (outputNode) outputNode.textContent = "Wczytano program z pliku XML.";
      } catch (error) {
        if (outputNode) outputNode.textContent = "Nie udało się wczytać XML: " + error.message;
      } finally {
        importInput.value = "";
      }
    });
  }

  if (window.ResizeObserver) {
    const observer = new ResizeObserver(() => Blockly.svgResize(workspace));
    observer.observe(workspaceNode);
  }
})();