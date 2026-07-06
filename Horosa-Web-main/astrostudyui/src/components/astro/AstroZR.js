import { Component } from 'react';
import { Row, Col, Radio, Popover, Divider, } from 'antd';
import * as AstroConst from '../../constants/AstroConst';
import * as AstroText from '../../constants/AstroText';
import * as AstroHelper from './AstroHelper';
import AstroChart from './AstroChart';
import ZodiacalRelease from './ZodiacalRelease';
import request from '../../utils/request';
import * as Constants from '../../utils/constants';
import { randomStr, } from '../../utils/helper';
import styles from '../../css/styles.less';

const RadioGroup = Radio.Group;

class AstroZR extends Component{
	constructor(props) {
		super(props);

		this.unmounted = false;

		this.changePoint = this.changePoint.bind(this);
		this.genConditionDom = this.genConditionDom.bind(this);
		this.requestDirection = this.requestDirection.bind(this);
		this.genNatalParams = this.genNatalParams.bind(this);
		this.requestData = this.requestData.bind(this);


		let qryparam = {};
		if(this.props.value){
			qryparam = this.genNatalParams(this.props.value);
		}
		this.state = {
			params: {
				...qryparam,
				stopLevelIdx: 3,
				startSign: null,
			},
			basePoint: AstroConst.PARS_FORTUNA,
			list: [],
		}

		if(this.props.hook){
			this.props.hook.fun = (chartObj)=>{
				if(this.unmounted || chartObj === undefined || chartObj === null){
					return;
				}
				let param = this.genNatalParams(chartObj);
				let params = {
					...this.state.params,
					...param,
				};
				this.setState({
					params: params
				}, ()=>{
					this.requestData();
				})
			};
		}
	}

	componentDidMount(){
		this.unmounted = false;
		this.requestData();
	}

	componentWillUnmount(){
		this.unmounted = true;
	}

	requestData(){
		let params = {
			...this.state.params
		};
		if(this.props.value){
			this.requestDirection(params);
		}
	}

	genNatalParams(chartObj){
		let qryparam = chartObj ? chartObj.params : {};
		if(qryparam.birth){
			let parts = qryparam.birth.split(' ');
			qryparam.date = parts[0];
			qryparam.time = parts[1];
		}
		let params = {
			date: qryparam.date,
			time: qryparam.time,
			zone: qryparam.zone,
			lon: qryparam.lon,
			lat: qryparam.lat,
			hsys: qryparam.hsys,
			tradition: qryparam.tradition,
		};
		return params;
	}

	async requestDirection(params){
		const data = await request(`${Constants.ServerRoot}/predict/zr`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]

		const st = {
			list: result.zr,
			params: {
				...params,
			},
		};

		this.setState(st);
	}

	changePoint(e){
		if(this.props.value === undefined || this.props.value === null){
			return;
		}
		let pnt = AstroHelper.getObject(this.props.value, e.target.value);
		let params = {
			...this.state.params,
			startSign: pnt.sign,
		}
		this.setState({
			params: params,
			basePoint: e.target.value
		}, ()=>{
			this.requestData()
		});
	}

	genConditionDom(chart){
		const radioStyle = {
			display: 'block',
			height: '30px',
			lineHeight: '30px',
		};

		let pnts = [
			AstroConst.PARS_FORTUNA, AstroConst.PARS_SPIRIT, AstroConst.PARS_MERCURY,
			AstroConst.PARS_VENUS, AstroConst.PARS_MARS, AstroConst.PARS_JUPITER,
			AstroConst.PARS_SATURN, 
			AstroConst.ASC, AstroConst.DESC, AstroConst.MC, AstroConst.IC
		];

		let radios = pnts.map((item, idx)=>{
			return (
				<Radio style={radioStyle} value={item} key={randomStr(8)}>
					<span style={{fontFamily: AstroConst.AstroFont}}>{AstroText.AstroMsg[item]}&nbsp;</span>
					<span style={{fontFamily: AstroConst.NormalFont}}>{AstroText.AstroTxtMsg[item]}&nbsp;</span>
				</Radio>
			)
		});

		return (
			<RadioGroup onChange={this.changePoint} value={this.state.basePoint}>
				{radios}
			</RadioGroup>
		);
	}

	render(){
		let height = this.props.height ? this.props.height : 760;
		let style = {
			height: (height-20) + 'px',
			overflowY:'auto', 
			overflowX:'hidden',
		};

		let condDom = null;
		if(this.props.value){
			condDom = this.genConditionDom(this.props.value);
		}
		
		return (
			<div>
				<Row gutter={6}>
					<Col span={14}>
						<AstroChart value={this.props.value} 
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}
							backgroundColor='aliceblue' height={height}
						/>

					</Col>
					<Col span={6}>
						<Divider>基于{AstroText.AstroTxtMsg[this.state.basePoint]}推运</Divider>
						<ZodiacalRelease 
							height={height}
							value={this.state.list}
						/>
					</Col>
					<Col span={4}>
						<div className={styles.scrollbar} style={style}>
							<Row>
								<Col span={24}>
									<Divider>推运基点选择</Divider>
									{condDom}
								</Col>
							</Row>
						</div>
					</Col>
				</Row>

			</div>
		);
	}
}

export default AstroZR
