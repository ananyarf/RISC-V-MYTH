(* blackbox *)
module avsddac (
    output       OUT,
    input  [9:0] D,
    input        VREFH,
    input        VREFL
);
endmodule

(* blackbox *)
module avsdpll (
    output CLK,
    input  VCO_IN,
    input  ENb_CP,
    input  ENb_VCO,
    input  REF
);
endmodule
