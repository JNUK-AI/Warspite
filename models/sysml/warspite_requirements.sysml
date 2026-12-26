package WarspiteRequirements {
    doc /* Normative requirements for Warspite. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-001-019'> SourceEncoding {
        doc /* The compiler shall reject invalid `UTF-8` input. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "1";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-035'> LineEndingNormalisation {
        doc /* The compiler shall replace carriage return sequences with single line feeds before tokenisation. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "2";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-020'> SourceSyntax {
        doc /* The compiler shall select the longest valid token at each source position. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "3";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-036'> NumericLiterals {
        doc /* The compiler shall reject malformed or out-of-range numeric literals. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "4";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-090'> NameSyntax {
        doc /* The compiler shall reject invalid value names, type names, or reserved names. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "5";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-004'> TextSyntax {
        doc /* The compiler shall reject invalid text literals. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "6";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-091'> Grammar {
        doc /* The compiler shall reject modules that do not obey the defined grammar. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "7";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-055'> BindingScope {
        doc /* The compiler shall reject duplicate value names, type names, or capability names in visible scopes. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "8";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-062'> BindingMutability {
        doc /* The compiler shall reject local capability bindings and assignment to an immutable binding or record field. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "9";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-024'> ControlFlow {
        doc /* The compiler shall reject functions that can finish without a return statement. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "10";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-092'> TypeSafety {
        doc /* The compiler shall reject expressions, calls, or assignments with incompatible types. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "11";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-079'> EvaluationOrder {
        doc /* The compiler shall preserve left-to-right operand evaluation and logical short-circuiting. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "12";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-026'> CheckedArithmetic {
        doc /* The compiler shall emit range checks for each `int` and `i64` arithmetic operation. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "13";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-038'> IntegerDivisionRemainder {
        doc /* The integer division helpers shall trap zero divisors and signed minimum overflow. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "14";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-039'> F64OperatorRestrictions {
        doc /* The compiler shall reject equality and remainder operators on `f64` operands. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "15";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-040'> F64RuntimeExecution {
        doc /* The floating-point runtime shall produce canonical finite `IEEE-754` results for arithmetic and tolerance operations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "16";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-041'> ConversionRejection {
        doc /* The compiler shall reject automatic conversions between `int`, `i64`, and `f64`. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "17";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-042'> RuntimeConversions {
        doc /* The conversion helpers shall enforce ties-to-even rounding and target integer range bounds. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "18";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-027'> IntegerRange {
        doc /* The integer guard shall accept only signed 32-bit integer values from `Number` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "19";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-043'> I64RangeGuard {
        doc /* The signed 64-bit integer guard shall accept only signed 64-bit values from `BigInt` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "20";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-044'> F64RangeGuard {
        doc /* The floating-point guard shall accept only finite `IEEE-754` `Number` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "21";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-045'> RecordDeclarations {
        doc /* The compiler shall reject empty, cyclic, or reserved-field `record` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "22";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-064'> RecordExpressions {
        doc /* The compiler shall reject invalid `record` literals, unknown field accesses, or record method calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "23";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-047'> UnionDeclarations {
        doc /* The compiler shall reject empty, duplicate-variant, or cyclic `union` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "24";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-048'> VariantConstruction {
        doc /* The compiler shall reject invalid union, `Option`, or `Result` variant constructors. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "25";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-097'> OptionResultTypes {
        doc /* The compiler shall validate data type arguments on `Option` and `Result` type expressions. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "26";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-050'> MatchExhaustiveness {
        doc /* The compiler shall reject non-exhaustive, duplicate, or redundant `match` arms. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "27";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-067'> CapabilityDeclarations {
        doc /* The compiler shall reject empty, duplicate-operation, reserved-operation, or capability-typed `capability` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "28";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-098'> CapabilityConfinement {
        doc /* The compiler shall reject `capability` types outside module function parameter lists. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "29";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-069'> CapabilityCalls {
        doc /* The compiler shall validate receiver capability types, operation names, and argument types on capability calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "30";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-099'> ListConstructionAndIntrinsics {
        doc /* The compiler shall reject empty untyped list literals, heterogeneous list elements, or invalid `List` calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "31";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-084'> TextIntrinsics {
        doc /* The compiler shall validate argument counts and types on qualified `Text` intrinsic calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "32";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-100'> CompositeStructuralEquality {
        doc /* The compiler shall reject equality operators on composite types that contain `f64` values. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "33";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-101'> CollectionAndEqualityRuntime {
        doc /* The collection runtime shall enforce allocation budgets, bounds checks, and structural equality traversal. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "34";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-102'> BytesAndUtf8Intrinsics {
        doc /* The compiler shall validate argument counts and types on qualified `Bytes` intrinsic calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "35";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-103'> AssociativeMapIntrinsics {
        doc /* The compiler shall reject invalid `Map` key types, empty constructors, or `Map` intrinsic calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "36";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-104'> BytesAndMapRuntime {
        doc /* The bytes and map runtime shall enforce canonical key order, `UTF-8` checks, and boundary copies. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "37";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-105'> ModuleBoundary {
        doc /* The compiler shall emit target modules with re-entrancy, argument count, and boundary value checks. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "38";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-106'> ResourceBound {
        doc /* Each backend shall limit one invocation to 65536 charged boundary, collection, call, and loop units. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "39";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-107'> MemorySafety {
        doc /* Each backend boundary shall preserve caller storage across all validated data and capability values. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "40";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-108'> DeterministicExecution {
        doc /* Each backend shall produce the same deterministic outcome, transcript, and error category for equal inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "41";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-096'> ExplicitCapabilities {
        doc /* The dispatch model shall permit host effects only through an explicit capability parameter. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "42";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-109'> CapabilityRuntime {
        doc /* Each capability runtime shall reject re-entrant module calls, host exceptions, and invalid capability return values. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "43";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-033'> TranslationLimits {
        doc /* The compiler shall reject block nesting above 128 levels inside a function. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "44";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-081'> ExpressionNestingLimit {
        doc /* The compiler shall reject expression nesting above 128 levels inside a statement. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "45";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-089'> TypeNestingLimit {
        doc /* The compiler shall reject type nesting above 128 levels in written or constructed types. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "46";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-111'> IrExpressionLowering {
        doc /* The compiler shall lower each validated expression into an acyclic typed expression arena. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "47";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-112'> IrStatementLowering {
        doc /* The compiler shall lower each validated statement block into an acyclic typed statement arena. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "48";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-113'> IrModuleAssembly {
        doc /* The compiler shall record validated types, capabilities, and functions in an intermediate module. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "49";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-114'> BytecodeModuleSchema {
        doc /* The bytecode schema shall represent module types, constants, and instructions with fixed binary layouts. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "50";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-115'> BytecodeFunctionLowering {
        doc /* The bytecode compiler shall lower intermediate functions into linear instruction and capability tables. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "51";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-116'> BytecodeEmissionAndEncoding {
        doc /* The bytecode emitter shall encode lowered modules into canonical little-endian binary streams. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "52";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-117'> BytecodeBinaryDecoding {
        doc /* The bytecode decoder shall reject truncated, trailing, non-canonical, or malformed binary sections. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "53";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-118'> BytecodeDeclarationVerification {
        doc /* The bytecode verifier shall reject cyclic declarations, invalid types, or unconfined capability slots. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "54";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-119'> BytecodeFlowVerification {
        doc /* The bytecode verifier shall reject untyped stacks, uninitialised locals, invalid refinements, or missing returns. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "55";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-120'> VmValueRepresentation {
        doc /* The virtual machine value model shall represent immutable scalars, `UTF-16` text, bytes, and composites. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "56";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-121'> VmIntegerOperations {
        doc /* The virtual machine shall enforce checked 32-bit and 64-bit integer arithmetic bounds. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "57";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-122'> VmFloatAndConversionOperations {
        doc /* The virtual machine shall enforce canonical finite `IEEE-754` arithmetic, tolerances, and numeric conversions. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "58";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-123'> VmListAndTextOperations {
        doc /* The virtual machine shall enforce budget charges and bounds on list and `UTF-16` text operations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "59";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-124'> VmBytesAndUtf8Operations {
        doc /* The virtual machine shall enforce byte bounds, pre-scan charges, and lossless `RFC 3629` `UTF-8` conversions. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "60";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-125'> VmMapAndEqualityOperations {
        doc /* The virtual machine shall enforce canonical map ordering, binary-search charges, and iterative structural equality. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "61";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-126'> VmInputBoundaryValidation {
        doc /* The virtual machine boundary shall validate host inputs and capability slots in declared order. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "62";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-127'> VmOutputBoundaryCloning {
        doc /* The virtual machine boundary shall clone mutable host outputs with exact wrapper and byte charges. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "63";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-128'> VmInterpreterAndCapabilities {
        doc /* The virtual machine interpreter shall execute verified frames with non-reentrant synchronous capability dispatch. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "64";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-129'> VmJsonParsing {
        doc /* The request parser shall reject malformed or excessively nested `JSON` input streams. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "65";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-130'> VmJsonValueCodec {
        doc /* The request codec shall translate tagged `JSON` values into host inputs and canonical outcomes. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "66";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-131'> VmStdioRunner {
        doc /* The execution runner shall run verified bytecode streams against scripted host capability transcripts. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "67";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-132'> VmJsonScalarScanning {
        doc /* The request scanner shall reject invalid `JSON` string escapes and number tokens. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "69";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-133'> VmHostJsonOutput {
        doc /* The host encoder shall produce canonical tagged `JSON` outcome values. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "70";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-110'> CompilerInterface {
        doc /* The compiler shall report the specified exit status and stream output for each target command. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.6";
            clause = "68";
            normType = "shall";
            uri = "WS-001.md";
        }
    }
}
