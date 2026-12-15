/* Blockly workspace for Robot Studio. Programs are simulated only. */
(() => {
  "use strict";
  if (!window.Blockly) {
    const output=document.getElementById("visual-output");
    if(output) output.textContent="Nie udało się załadować Blockly. Sprawdź połączenie z internetem i odśwież aplikację.";
    return;
  }

  Blockly.Blocks.robot_start = {
    init() {
      this.appendDummyInput().appendField("kiedy program startuje");
      this.setNextStatement(true);
      this.setColour(210);
      this.setTooltip("Początek programu.");
      this.setDeletable(false);
    }
  };
  Blockly.Blocks.robot_wait = {
    init() {
      this.appendDummyInput()
        .appendField("czekaj")
        .appendField(new Blockly.FieldNumber(1, 0, 30, 0.5), "SECONDS")
        .appendField("sekund");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(160);
    }
  };
  Blockly.Blocks.robot_if_distance = {
    init() {
      this.appendDummyInput()
        .appendField("sprawdź, czy odległość jest mniejsza niż")
        .appendField(new Blockly.FieldNumber(20, 1, 500, 1), "CM")
        .appendField("cm");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(120);
      this.setTooltip("Warunek jest sprawdzany w symulatorze na podstawie odległości testowej.");
    }
  };
  Blockly.Blocks.robot_emotion = {
    init() {
      this.appendDummyInput()
        .appendField("ustaw emocję")
        .appendField(new Blockly.FieldDropdown([
          ["neutralna", "neutral"],
          ["radość", "happy"],
          ["smutek", "sad"],
          ["zdziwienie", "surprised"],
          ["złość", "angry"]
        ]), "EMOTION");
      this.setPreviousStatement(true);
      this.setNextStatement(true);
      this.setColour(285);
    }
  };
  Blockly.Blocks.robot_stop = {
    init() {
      this.appendDummyInput().appendField("zatrzymaj program");
      this.setPreviousStatement(true);
      this.setColour(0);
      this.setTooltip("Kończy symulowaną sekwencję.");
    }
  };

  const defaultXml = `<xml xmlns="https://developers.google.com/blockly/xml">
    <block type="robot_start" x="30" y="30">
      <next>
        <block type="robot_if_distance">
          <next>
            <block type="robot_emotion">
              <next><block type="robot_stop"></block></next>
            </block>
          </next>
        </block>
      </next>
    </block>
  </xml>`;

  const workspace = Blockly.inject("blockly-workspace", {
    toolbox: document.getElementById("blockly-toolbox"),
    trashcan: true,
    sounds: false,
    grid: {spacing: 20, length: 3, colour: "#344257", snap: true},
    zoom: {controls: true, wheel: true, startScale: 0.95, maxScale: 1.5, minScale: 0.5, scaleSpeed: 1.1},
    move: {scrollbars: true, drag: true, wheel: true}
  });

  function loadXml(xmlText) {
    workspace.clear();
    const dom=Blockly.utils.xml.textToDom(xmlText);
    Blockly.Xml.domToWorkspace(dom,workspace);
  }

  try {
    const saved=localStorage.getItem("robot-studio-blockly-v1");
    loadXml(saved||defaultXml);
  } catch {
    loadXml(defaultXml);
  }

  workspace.addChangeListener(event => {
    if(event.isUiEvent) return;
    try {
      localStorage.setItem("robot-studio-blockly-v1",Blockly.Xml.domToText(Blockly.Xml.workspaceToDom(workspace)));
    } catch {}
  });

  function toProgram() {
    const program=[];
    const blocks=workspace.getTopBlocks(true);
    for(const top of blocks) {
      let block=top;
      while(block) {
        if(block.type==="robot_start") program.push({type:"start"});
        else if(block.type==="robot_wait") program.push({type:"wait",seconds:block.getFieldValue("SECONDS")});
        else if(block.type==="robot_if_distance") program.push({type:"if_distance_below",cm:block.getFieldValue("CM")});
        else if(block.type==="robot_emotion") program.push({type:"set_emotion",emotion:block.getFieldValue("EMOTION")});
        else if(block.type==="robot_stop") program.push({type:"stop"});
        else throw new Error("Nieobsługiwany blok: "+block.type);
        block=block.getNextBlock();
      }
    }
    if(!program.length) throw new Error("Dodaj co najmniej jeden blok do programu.");
    if(program.length>100) throw new Error("Program może mieć maksymalnie 100 bloków.");
    return program;
  }

  window.RobotBlocks = {
    toProgram,
    reset() {
      loadXml(defaultXml);
      try { localStorage.removeItem("robot-studio-blockly-v1"); } catch {}
    }
  };
})();
