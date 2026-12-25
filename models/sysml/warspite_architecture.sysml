package WarspiteArchitecture {
    doc /* Architectural module hierarchy and allowed dependency graph for Warspite. */

    part def ModuleDagSpec {
        doc /* Declares allowed C++23 module directories and dependency edges. */
        attribute compilerDeps : String = "";
        attribute fuzzDeps : String = "compiler";
        attribute hostDeps : String = "compiler";
    }

    part def CompilerModule {
        doc /* Warspite C++23 compiler module mapped to src/compiler. */
    }

    part def FuzzTestModule {
        doc /* Bounded libFuzzer test module mapped to tests/fuzz. */
    }

    part def HostTestModule {
        doc /* Host compiler test module mapped to tests/host. */
    }

    part def WarspiteSystem {
        doc /* Top-level architectural assembly for Warspite. */
        part compiler : CompilerModule;
        part fuzz : FuzzTestModule;
        part host : HostTestModule;
        part dagSpec : ModuleDagSpec;
    }

    part warspiteInstance : WarspiteSystem;
}
